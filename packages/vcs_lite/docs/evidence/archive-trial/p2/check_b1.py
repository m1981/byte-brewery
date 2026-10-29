"""Actual immutable B1 settings module reads actual P2 output; all writes are temporary."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from dataclasses import replace

from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore

B1 = '5dafd1eec8d2aeb3f774917dba4a62391bd37a3c'
MODULE = 'packages/vcs_lite/src/vcs_lite/core/settings.py'


def main():
    # Run from the real trial worktree (not an export without .git).
    tag = subprocess.check_output(['git', 'rev-parse', 'trial-archive-b1'], text=True).strip()
    assert tag == B1, (tag, B1)
    source = subprocess.check_output(['git', 'show', f'{B1}:{MODULE}'])
    with tempfile.TemporaryDirectory(prefix='p2-b1-') as directory:
        root = Path(directory).resolve()
        old = root/'b1_settings.py'; old.write_bytes(source)
        store = SettingsStore(root/'settings.json')
        store.save(replace(store.load(), rootdir=str(root/'repos'), repos=('alpha', 'beta', 'ghost')))
        service = ArchiveService(store)
        service.enable(service.prepare(store.load()))
        service.migrate_batch(store.load(), 1)
        original = service.execute(store.load(), 'archive', str(root/'repos'/'beta'), 'A')
        store.disable_archive_exposure(store.load())
        before = store.load()
        script = '''import importlib.util, sys
from pathlib import Path
from dataclasses import replace
spec = importlib.util.spec_from_file_location('old_settings', sys.argv[1])
m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
s = m.SettingsStore(Path(sys.argv[2])); current = s.load()
s.save(replace(current, markdown_theme='dark'))
try: s.save(replace(s.load(), repos=()))
except m.SettingsError: pass
else: raise AssertionError('B1 accepted legacy forget')
'''
        def run(code):
            process = subprocess.run([sys.executable, '-c', code, str(old), str(store.path)],
                                     capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            assert process.returncode == 0, process.stderr
        run(script)
        after = service.load()
        assert before.extra_json == after.extra_json
        assert before.archived_repos == after.archived_repos and after.delete_retired and not after.archive_enabled
        assert after.markdown_theme == 'dark'
        raw = store.path.read_bytes()
        replay = service.execute(before, 'archive', str(root/'repos'/'beta'), 'A')
        assert replay.replayed and replay.generation == original.generation and store.path.read_bytes() == raw
        while json.loads(store.load().extra_json)['archive_v1']['pending']:
            service.migrate_batch(store.load(), 1)
        completed = store.load()
        run(script + "s.save(replace(s.load(), repos=s.load().repos + ('new-from-b1',)))\n")
        extended = service.migrate_batch(store.load(), 1)
        meta = json.loads(extended.extra_json)['archive_v1']
        assert meta['entries'][str(root/'repos'/'new-from-b1')] == 'new-from-b1'
        assert meta['receipts'] == json.loads(completed.extra_json)['archive_v1']['receipts']
        assert extended.archived_repos == completed.archived_repos
        raw = store.path.read_bytes()
        service.migrate_batch(extended, 1)
        assert store.path.read_bytes() == raw
        print(json.dumps({'compatible': True, 'b1_commit': B1, 'b1_settings_sha256': hashlib.sha256(source).hexdigest(),
                          'actual_p2_data': True, 'partial_progress_preserved': True,
                          'archive_and_receipt_preserved': True, 'replay_when_off_read_only': True,
                          'b1_addition_after_completed_backfill_catalogued': True, 'final_repeat_no_write': True}, indent=2))


if __name__ == '__main__': main()
