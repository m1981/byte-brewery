"""Reproduce P3 in a NEW isolated output directory. No writes to existing demo/user data."""
from dataclasses import replace
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from vcs_lite.core.gitcli import GitCli
from vcs_lite.core.settings import SettingsStore
from procedure import create_fixture, assess, switch, applicable, write_json, digest
from check_b1 import check


def main(folder):
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=False)
    cohorts=create_fixture(folder/'fixture')
    env=dict(os.environ,GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',
             GIT_AUTHOR_NAME='Trial',GIT_AUTHOR_EMAIL='trial@example.invalid',
             GIT_COMMITTER_NAME='Trial',GIT_COMMITTER_EMAIL='trial@example.invalid',PYTHONDONTWRITEBYTECODE='1')
    git=GitCli(env=env)
    for name in ('alpha','beta'):
        repo=folder/'fixture/repos'/name
        for args in [('init','-q','-b','main'),('add','README.txt'),('commit','-qm','P3 fixture')]:
            result=git.run(repo,*args);assert result.ok,result.message
    notes={str(p):digest(p) for p in (folder/'fixture').glob('*/notes/*')}
    write_json(folder/'start.json',assess(cohorts))
    def stop(name):
        if name=='control':raise OSError('controlled interruption between cohorts')
    partial=switch(cohorts,stop)
    assert not partial['ready'] and partial['cohorts']['pilot']['ready']
    write_json(folder/'partial.json',partial)
    pilot_raw=cohorts['pilot'].read_bytes()
    ready=switch(cohorts)
    assert ready['ready'] and cohorts['pilot'].read_bytes()==pilot_raw
    assert notes=={str(p):digest(p) for p in (folder/'fixture').glob('*/notes/*')}
    write_json(folder/'ready-before-change.json',ready)
    # Validate the serialized report, not only an in-memory Python object.
    assert applicable(json.loads((folder/'ready-before-change.json').read_text()),cohorts)
    store=SettingsStore(cohorts['control'])
    store.save(replace(store.load(),markdown_theme='dark'))
    assert not applicable(ready,cohorts)
    write_json(folder/'stale-evidence.json',{'old_pass_applicable':False,'changed':'control markdown_theme','old_sha256':ready['cohorts']['control']['sha256'],'new_sha256':digest(cohorts['control'])})
    final=assess(cohorts);assert final['ready'] and applicable(final,cohorts)
    write_json(folder/'ready-final.json',final)
    write_json(folder/'b1-b0.json',check(cohorts))
    ui={}
    for name,path in cohorts.items():
        copy=folder/'ui-copies'/name
        shutil.copytree(path.parent,copy)
        run=subprocess.run([sys.executable,str(Path(__file__).with_name('check_ui.py')),str(copy/'settings.json')],capture_output=True,text=True,env=env)
        (folder/f'ui-{name}.log').write_text(run.stdout+run.stderr)
        assert run.returncode==0,run.stdout+run.stderr
        ui[name]=json.loads(run.stdout)
    write_json(folder/'ui.json',ui)
    assert applicable(final,cohorts)
    print(json.dumps({'ready':True,'folder':str(folder),'b1_compatible':True,'b0_rejected':True,'ui_both_cohorts':True},indent=2))


if __name__=='__main__':main(sys.argv[1])
