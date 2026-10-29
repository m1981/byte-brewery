"""Immutable B1/B0 stores on copies of both actual P3 cohorts; no B1 GUI claim."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from vcs_lite.core.settings import SettingsStore
from procedure import digest

B1 = '5dafd1eec8d2aeb3f774917dba4a62391bd37a3c'
B0 = 'c316fb77fe686dee8ecee0849ca1eef2be451843'
MODULE = 'packages/vcs_lite/src/vcs_lite/core/settings.py'
RUNNER = '''import importlib.util, json, sys
from dataclasses import replace
from pathlib import Path
spec=importlib.util.spec_from_file_location('candidate',sys.argv[1])
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
s=m.SettingsStore(Path(sys.argv[2]))
before=json.loads(s.path.read_text())
for field,value in [('markdown_theme','dark'),('list_view','project'),('history_height',333)]:
    s.save(replace(s.load(),**{field:value}))
after=json.loads(s.path.read_text())
protected=['rootdir','repos','delete_retired','archive_enabled','archived_repos','archive_v1']
preserved=all(before[k]==after.get(k) for k in protected)
raw=s.path.read_bytes()
try:s.save(replace(s.load(),repos=()))
except m.SettingsError: refused=True
else:refused=False
print(json.dumps({'preserved':preserved,'refused':refused,'refusal_unchanged':s.path.read_bytes()==raw}))
'''


def check(cohorts):
    assert subprocess.check_output(['git','rev-parse','trial-archive-b1'],text=True).strip()==B1
    results = {}
    with tempfile.TemporaryDirectory(prefix='p3-rollback-') as temp:
        root = Path(temp)
        for name,path in cohorts.items():
            original = digest(path)
            copied = root/name/'settings.json'; copied.parent.mkdir(); copied.write_bytes(path.read_bytes())
            store = SettingsStore(copied)
            before = store.load()
            store.disable_archive_exposure(before)
            after = store.load()
            assert after.delete_retired and not after.archive_enabled
            assert before.extra_json==after.extra_json and before.repos==after.repos and before.archived_repos==after.archived_repos
            rollback = copied.read_bytes()
            results[name] = {'source_sha256':original,'rollback_preserved':True,'candidates':{}}
            for label,commit in [('B1',B1),('B0',B0)]:
                source=subprocess.check_output(['git','show',f'{commit}:{MODULE}'])
                module=root/f'{label}.py';module.write_bytes(source)
                copied.write_bytes(rollback)
                run=subprocess.run([sys.executable,'-c',RUNNER,str(module),str(copied)],capture_output=True,text=True)
                assert run.returncode==0,run.stderr
                result=json.loads(run.stdout)
                compatible=all(result.values())
                assert compatible==(label=='B1'),result
                results[name]['candidates'][label]={'commit':commit,'module_sha256':hashlib.sha256(source).hexdigest(),
                                                   'compatible':compatible,**result}
            assert digest(path)==original
    return {'cohorts':results,'scope':'actual P3 data copies; settings store only, not B1 GUI'}
