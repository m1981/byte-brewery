"""Kill two behavior mutations in disposable copies; never mutate delivery sources."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[4]
OUTPUT = Path(__file__).resolve().parent
MUTANTS = [
    ('reexecute-receipt',
     "                return ArchiveResult(current, receipt['state'], receipt['generation'], replayed=True)",
     '                expected = current  # mutant: re-execute an already committed command',
     'test_req_vcs_051_retry_does_not_undo_restore'),
    ('backfill-reactivates',
     '            return self._save(current, meta)\n\n    def enable',
     "            return self._save(current, meta, repos=current.repos + tuple(known_name for archived_path, known_name in self._known(current, meta).items() if archived_path in current.archived_repos), archived_repos=())\n\n    def enable",
     'test_at_vcs_077_interrupted_batch_another_process_and_resume'),
]


def main():
    outcomes = []
    source = (PACKAGE/'src/vcs_lite/core/archive.py').read_text()
    for name, before, after, test in MUTANTS:
        assert source.count(before) == 1, name
        with tempfile.TemporaryDirectory(prefix='p2-mutant-') as directory:
            root = Path(directory)
            for folder in ('src', 'tests'):
                shutil.copytree(PACKAGE/folder, root/folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            shutil.copyfile(PACKAGE/'pyproject.toml', root/'pyproject.toml')
            mutated = source.replace(before, after)
            (root/'src/vcs_lite/core/archive.py').write_text(mutated)
            process = subprocess.run([sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q',
                                      f'tests/core/test_archive_commands.py::{test}'], cwd=root,
                                     env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), capture_output=True, text=True)
            log = process.stdout + process.stderr
            (OUTPUT/f'mutant-{name}.log').write_text(log)
            killed = process.returncode == 1 and 'AssertionError' in log and 'ERROR collecting' not in log
            outcomes.append({'name': name, 'test': test, 'exit_code': process.returncode, 'killed_by_behavior': killed,
                             'mutant_sha256': hashlib.sha256(mutated.encode()).hexdigest()})
            assert killed, log
    (OUTPUT/'mutants.json').write_text(json.dumps({'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                                                 'outcomes': outcomes}, indent=2)+'\n')
    print(json.dumps(outcomes, indent=2))


if __name__ == '__main__': main()
