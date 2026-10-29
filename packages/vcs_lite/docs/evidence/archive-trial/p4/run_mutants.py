"""Mutation checks only in fresh disposable package copies; never edit release sources."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[4]
TARGET = 'src/vcs_lite/core/settings.py'
CASES = [
    ('forget-guard',
     'if current.root_path.resolve() != candidate.root_path.resolve() or not set(current.repos).issubset(candidate.repos):',
     'if False:', 'tests/core/test_archive_final.py::test_at_vcs_084_legacy_forget_is_always_refused'),
    ('incomplete-catalog', '(not allow_new and stored != known)',
     'False', 'tests/core/test_archive_final.py::test_at_vcs_083_incomplete_p3_is_rejected_read_only[missing_entry]'),
]


def main(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    results={}
    with tempfile.TemporaryDirectory(prefix='p4-mutants-') as folder:
        for name,old,new,test in CASES:
            copied=Path(folder)/name
            shutil.copytree(PACKAGE,copied,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache'))
            path=copied/TARGET;source=path.read_text();assert source.count(old)==1
            path.write_text(source.replace(old,new))
            run=subprocess.run([sys.executable,'-m','pytest','-p','no:cacheprovider','-q',test],cwd=copied,
                               env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True)
            log=run.stdout+run.stderr;(output/(name+'.log')).write_text(log)
            assert run.returncode==1 and 'DID NOT RAISE' in log,log
            results[name]={'killed':True,'returncode':run.returncode,'test':test,'reason':'missing required refusal'}
    (output/'mutants.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results))


if __name__=='__main__':main(sys.argv[1])
