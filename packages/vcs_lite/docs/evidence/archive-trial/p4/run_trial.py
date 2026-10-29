"""Reproduce P3 gate -> P4 on NEW isolated files, using immutable historical sources."""
from dataclasses import replace
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore

P3 = '200e27187ff3515f1623dedf24c082a5135892ef'
B1 = '5dafd1eec8d2aeb3f774917dba4a62391bd37a3c'
B0 = 'c316fb77fe686dee8ecee0849ca1eef2be451843'
MODULE = 'packages/vcs_lite/src/vcs_lite/core/settings.py'
PACKAGE = Path(__file__).resolve().parents[4]


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, data): Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def old_module(repository, commit, destination, label):
    source = subprocess.check_output(['git','-C',str(repository),'show',f'{commit}:{MODULE}'])
    path = destination/f'{label}.py'; path.write_bytes(source)
    spec = importlib.util.spec_from_file_location(f'p4_history_{label}', path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, hashlib.sha256(source).hexdigest()


def main(folder, repository):
    folder = Path(folder).resolve(); folder.mkdir(parents=True, exist_ok=False)
    history = folder/'historical'; history.mkdir()
    archive = subprocess.check_output(['git','-C',str(repository),'archive',P3,'packages/vcs_lite'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar: tar.extractall(history, filter='data')
    package = history/'packages/vcs_lite'
    code = '''import json,sys
from pathlib import Path
from procedure import create_fixture,switch,assess,applicable
folder=Path(sys.argv[1])
cohorts=create_fixture(folder/'fixture')
report=switch(cohorts)
assert report['ready'] and applicable(report,cohorts)
(folder/'p3-gate.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({name:str(path) for name,path in cohorts.items()}))
'''
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join([
        str(package/'src'),str(package/'docs/evidence/archive-trial/p3')]))
    run = subprocess.run([sys.executable,'-c',code,str(folder)],env=env,capture_output=True,text=True)
    (folder/'p3-create.log').write_text(run.stdout+run.stderr)
    assert run.returncode == 0, run.stderr
    cohorts = {name:Path(path) for name,path in json.loads(run.stdout).items()}
    # No other processes write these newly created fixtures; gate immediately precedes migration.
    modules = {label:old_module(repository, commit, history, label)
               for label,commit in [('B1',B1),('P3',P3),('B0',B0)]}
    result = {'input_release':P3, 'writers':'isolated fixtures; history subprocess exited before gate/import',
              'gate_sha256':digest(folder/'p3-gate.json'), 'cohorts':{}}
    for name,path in cohorts.items():
        before = json.loads(path.read_text()); input_hash = digest(path)
        snapshots = {label:module.SettingsStore(path).load() for label,(module,_) in modules.items() if label != 'B0'}
        notes = {str(p.relative_to(path.parent)):digest(p) for p in (path.parent/'notes').glob('*')}
        saved = folder/'input'/name; saved.mkdir(parents=True); shutil.copy2(path,saved/'settings.json')
        store = SettingsStore(path); final = store.start(); migrated = json.loads(path.read_text())
        assert migrated['schema_version'] == 3 and {'delete_retired','archive_enabled'}.isdisjoint(migrated)
        for key in before.keys()-{'schema_version','generation','delete_retired','archive_enabled'}:
            assert before[key] == migrated[key],key
        raw = path.read_bytes(); assert store.start().revision == final.revision and path.read_bytes() == raw
        old_results = {}
        for label in ('B1','P3'):
            module,source_hash = modules[label]; historical_store = module.SettingsStore(path)
            observations = {}
            for operation,execute in [('fresh',historical_store.load),
                                      ('stale',lambda:historical_store.save(replace(snapshots[label],repos=())))]:
                try: execute()
                except module.SettingsError as error: observations[operation] = str(error)
                else: raise AssertionError(label+' unexpectedly accepted schema3')
                assert path.read_bytes() == raw
            old_results[label] = {'source_sha256':source_hash,'refused_unchanged':True,**observations}
        b0,source_hash = modules['B0']; unsafe = folder/f'unsafe-{name}.json'; unsafe.write_bytes(raw)
        b0_store = b0.SettingsStore(unsafe); b0_store.save(replace(b0_store.load(),repos=()))
        unsafe_data = json.loads(unsafe.read_text())
        assert unsafe_data['repos'] == [] and 'archive_v1' not in unsafe_data
        old_results['B0'] = {'source_sha256':source_hash,'unsafe':True,'forgot_entries_and_metadata':True}
        service = ArchiveService(store); alpha = str(final.root_path/'alpha')
        replay = service.execute(final,'archive',alpha,'archive-alpha')
        assert replay.replayed and 'alpha' in replay.settings.repos and path.read_bytes() == raw
        service.execute(store.load(),'archive',alpha,'p4-A')
        service.execute(store.load(),'restore',alpha,'p4-B')
        raw = path.read_bytes()
        assert service.execute(final,'archive',alpha,'p4-A').replayed
        assert path.read_bytes() == raw and 'alpha' in store.load().repos
        assert notes == {str(p.relative_to(path.parent)):digest(p) for p in (path.parent/'notes').glob('*')}
        result['cohorts'][name] = {'input_sha256':input_hash,'final_sha256':digest(path),
            'generation':store.load().generation,'revision':store.load().revision,
            'notes':notes,'preserved':True,'replay_after_restore':True,'historical_code':old_results}
        shutil.copytree(path.parent,folder/'final-data'/name)
    # Real composition root, widgets and restart on copies; script never edits the input snapshots.
    env = dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(PACKAGE/'src'))
    for name in ('pilot','control','new'):
        ui_path = folder/'ui'/name/'settings.json'; ui_path.parent.mkdir(parents=True)
        if name != 'new': shutil.copy2(cohorts[name],ui_path)
        run = subprocess.run([sys.executable,str(Path(__file__).with_name('check_ui.py')),str(ui_path)],
                             env=env,capture_output=True,text=True)
        (folder/f'ui-{name}.log').write_text(run.stdout+run.stderr)
        assert run.returncode == 0,run.stdout+run.stderr
        result.setdefault('ui',{})[name] = json.loads(run.stdout)
    write(folder/'result.json',result)
    print(json.dumps({'folder':str(folder),'passed':True,'cohorts':list(cohorts),'ui':list(result['ui'])}))


if __name__ == '__main__': main(sys.argv[1],sys.argv[2])
