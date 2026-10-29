"""Mutate only disposable package copies; demand assertion failures from P3 controls."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PACKAGE=Path(__file__).resolve().parents[4]
OUTPUT=Path(__file__).resolve().parent
MUTANTS=[
    ('ignore-catalog', "if meta['pending'] or meta['entries'] != dict(active+archived):", "if meta['pending']:",
     'test_at_vcs_081_readiness_rejects_incomplete_material[missing_catalog]'),
    ('trust-stale-pass', "return report.get('ready') is True and current['ready'] and report == current",
     "return report.get('ready') is True and current['ready']", 'test_req_vcs_056_stale_pass_rejected_after_preference_change'),
]


def main():
    source=(OUTPUT/'procedure.py').read_text()
    outcomes=[]
    for name,before,after,test in MUTANTS:
        assert source.count(before)==1
        with tempfile.TemporaryDirectory(prefix='p3-mutant-') as temp:
            root=Path(temp)/'package'
            shutil.copytree(PACKAGE,root,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
            mutant=source.replace(before,after)
            (root/'docs/evidence/archive-trial/p3/procedure.py').write_text(mutant)
            run=subprocess.run([sys.executable,'-m','pytest','-p','no:cacheprovider','-q',
                                f'tests/core/test_archive_p3.py::{test}'],cwd=root,capture_output=True,text=True,
                               env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
            log=run.stdout+run.stderr
            (OUTPUT/f'mutant-{name}.log').write_text(log)
            killed=run.returncode==1 and 'AssertionError' in log and 'ERROR collecting' not in log
            outcomes.append({'name':name,'test':test,'exit':run.returncode,'killed_by_behavior':killed,
                             'mutant_sha256':hashlib.sha256(mutant.encode()).hexdigest()})
            assert killed,log
    (OUTPUT/'mutants.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'outcomes':outcomes},indent=2)+'\n')
    print(json.dumps(outcomes,indent=2))


if __name__=='__main__':main()
