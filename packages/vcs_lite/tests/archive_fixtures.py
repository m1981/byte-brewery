"""Independent complete P3 input for current P4 boundary tests."""
import json
from vcs_lite.core.settings import SettingsStore

def p3_data(root):
    root = root.resolve()
    return {'schema_version': 2, 'generation': 9, 'rootdir': str(root),
            'repos': ['alpha', 'missing'], 'archived_repos': [str(root/'beta')],
            'archive_enabled': True, 'delete_retired': True,
            'markdown_theme': 'dark', 'list_view': 'project', 'history_height': 321,
            'extension': {'keep': [1, 'future']},
            'archive_v1': {'version': 1, 'root': str(root),
                'entries': {str(root/n): n for n in ('alpha','missing','beta')}, 'pending': [],
                'receipts': {'A': {'action':'archive', 'path':str(root/'alpha'), 'state':'archived', 'generation':7},
                             'B': {'action':'restore', 'path':str(root/'alpha'), 'state':'active', 'generation':8},
                             'C': {'action':'archive', 'path':str(root/'beta'), 'state':'archived', 'generation':9}}}}


def p3_store(tmp_path, data=None):
    path = tmp_path/'settings.json'
    path.write_text(json.dumps(data if data is not None else p3_data(tmp_path/'repos')))
    return SettingsStore(path)


