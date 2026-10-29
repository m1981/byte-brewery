"""Execute a candidate on isolated schema-2 data; exit 0=compatible, 1=reject, 2=runner error.

Run with the candidate package src on PYTHONPATH. This is a trial rollback check,
not a general release certification or permission to use personal settings.
"""
from dataclasses import replace
import json
from pathlib import Path
import tempfile

from vcs_lite.core.settings import SettingsStore, SettingsError
import vcs_lite.core.settings as implementation


def check():
    with tempfile.TemporaryDirectory(prefix='vcs-b1-compat-') as folder:
        root = Path(folder).resolve()
        path = root/'settings.json'
        # Produced independently of Settings.to_dict, as a prospective P2 producer would.
        before = {'schema_version': 2, 'generation': 12, 'rootdir': str(root/'repos'),
                  'repos': ['alpha'], 'delete_retired': True, 'archive_enabled': True,
                  'archived_repos': [str(root/'repos'/'ghost')],
                  'migration': {'last': 'ghost'}, 'receipts': {'archive-A': {'result': 'done'}}}
        path.write_text(json.dumps(before))
        store = SettingsStore(path)
        store.save(replace(store.load(), markdown_theme='dark'))
        after = json.loads(path.read_text())
        lost = [key for key in before if key != 'generation' and after.get(key) != before[key]]
        bytes_before_forget = path.read_bytes()
        rejected = False
        try:
            store.save(replace(store.load(), repos=()))
        except SettingsError:
            rejected = True
        unchanged = path.read_bytes() == bytes_before_forget
        verdict = not lost and rejected and unchanged and after.get('generation') == 13
        return {'compatible': verdict, 'source': implementation.__file__, 'lost_or_changed_keys': lost,
                'legacy_forget_rejected': rejected, 'refusal_preserves_bytes': unchanged,
                'generation_advanced': after.get('generation') == 13,
                'scope': 'independent schema-2 fixture, not actual P2 or production deployment'}


if __name__ == '__main__':
    try:
        result = check()
    except Exception as exc:
        print(json.dumps({'runner_error': type(exc).__name__, 'message': str(exc)}))
        raise SystemExit(2)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['compatible'] else 1)
