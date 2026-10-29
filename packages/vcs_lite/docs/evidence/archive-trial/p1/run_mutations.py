"""Four controlled faults in disposable package copies; never edit the delivery."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

FAULTS = [
    ('no_revision_check', 'core/settings.py',
     'if settings.revision != current.revision:', 'if False:',
     'tests/core/test_archive_compatibility.py::test_req_vcs_048_revision_detects_changed_bytes_even_without_generation_change'),
    ('no_retirement_guard', 'core/settings.py',
     'if current.delete_retired:', 'if False:',
     'tests/core/test_archive_compatibility.py::test_at_vcs_073_removal_after_policy_is_refused_even_with_flag_off'),
    ('archive_lost_on_write', 'core/settings.py',
     'payload = json.dumps(candidate.to_dict(), ensure_ascii=False, indent=2, allow_nan=False)',
     'candidate = replace(candidate, archived_repos=())\n                payload = json.dumps(candidate.to_dict(), ensure_ascii=False, indent=2, allow_nan=False)',
     'tests/core/test_archive_compatibility.py::test_at_vcs_071_preferences_preserve_archive_and_future_metadata'),
    ('memory_before_save', 'app/model.py',
     'saved = self._save_settings(candidate)', 'self._settings = candidate\n        saved = self._save_settings(candidate)',
     'tests/app/test_archive_model.py::test_at_vcs_074_failed_save_leaves_model_and_selection_unchanged'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    package, output = args.package.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for name, relative, old, new, test in FAULTS:
        with tempfile.TemporaryDirectory(prefix='vcs-b1-mutant-') as folder:
            clone = Path(folder)
            for directory in ('src', 'tests'):
                shutil.copytree(package/directory, clone/directory, ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copyfile(package/'pyproject.toml', clone/'pyproject.toml')
            target = clone/'src/vcs_lite'/relative
            original = target.read_text()
            assert original.count(old) == 1, name
            target.write_text(original.replace(old, new, 1))
            env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(clone/'src')}
            result = subprocess.run([sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', test],
                                    cwd=clone, env=env, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=30)
            (output/(name+'.log')).write_text(result.stdout)
            correct_reason = ('AssertionError' in result.stdout or 'DID NOT RAISE' in result.stdout)
            killed = result.returncode == 1 and correct_reason and 'ERROR collecting' not in result.stdout
            results.append({'mutant': name, 'test': test, 'exit_code': result.returncode,
                            'killed_by_behavior': killed, 'original_sha256': hashlib.sha256(original.encode()).hexdigest(),
                            'mutant_sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    (output/'results.json').write_text(json.dumps(results, indent=2)+'\n')
    print(json.dumps(results, indent=2))
    return 0 if all(r['killed_by_behavior'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
