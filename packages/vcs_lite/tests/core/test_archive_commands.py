"""Behavioral oracles for the bounded P2 trial."""
import json
import os
from dataclasses import replace
from pathlib import Path
import subprocess
import sys

import pytest

from vcs_lite.core.settings import Settings, SettingsError, SettingsStore


@pytest.fixture
def case(tmp_path):
    from vcs_lite.core.archive import ArchiveService
    root = tmp_path.resolve() / 'repos'
    root.mkdir()
    for name in ('alpha', 'beta'):
        (root / name / '.git').mkdir(parents=True)
    store = SettingsStore(tmp_path / 'settings.json')
    store.save(replace(store.load(), rootdir=str(root), repos=('alpha', 'beta', 'ghost')))
    return store, ArchiveService(store), root


def ready(case):
    store, service, root = case
    return store.load()


def metadata(settings):
    return json.loads(settings.extra_json)['archive_v1']




def test_at_vcs_075_restart_restore_missing_repo_and_note(case, tmp_path):
    from vcs_lite.core.archive import ArchiveService
    store, service, root = case
    initial = ready(case)
    note = tmp_path / 'notes' / 'sentinel.md'
    note.parent.mkdir()
    note.write_bytes(b'unchanged\n')
    for name in ('alpha', 'ghost'):
        path = str(root / name)
        result = service.execute(store.load(), 'archive', path, f'archive-{name}')
        assert name not in result.settings.repos
        assert path in result.settings.archived_repos
        restarted = ArchiveService(SettingsStore(store.path))
        restored = restarted.execute(store.load(), 'restore', path, f'restore-{name}')
        assert name in restored.settings.repos
        assert path not in restored.settings.archived_repos
        assert metadata(restored.settings)['entries'][path] == name
    assert note.read_bytes() == b'unchanged\n'
    assert (root / 'alpha' / '.git').is_dir()
    assert not (root / 'ghost').exists()


def test_at_vcs_076_lost_ack_and_old_retry_after_restore(case):
    store, service, root = case
    expected = ready(case)
    path = str(root / 'alpha')
    committed = service.execute(expected, 'archive', path, 'A')
    raw = store.path.read_bytes()
    retried = service.execute(expected, 'archive', path, 'A')
    assert retried.replayed and retried.state == 'archived'
    assert retried.generation == committed.generation
    assert retried.settings.generation == committed.settings.generation
    assert store.path.read_bytes() == raw
    restored = service.execute(store.load(), 'restore', path, 'B')
    raw = store.path.read_bytes()
    historical = service.execute(expected, 'archive', path, 'A')
    assert historical.replayed and historical.state == 'archived'
    assert 'alpha' in historical.settings.repos
    assert historical.settings.generation == restored.settings.generation
    assert len(metadata(historical.settings)['receipts']) == 2
    assert store.path.read_bytes() == raw
    for action, target in [('restore', path), ('archive', str(root / 'beta'))]:
        with pytest.raises(SettingsError):
            service.execute(expected, action, target, 'A')
        assert store.path.read_bytes() == raw


@pytest.mark.parametrize('invalid', ['outside', 'relative', 'unknown', 'empty_id', 'action', 'stale'])
def test_req_vcs_050_invalid_commands_preserve_bytes(case, invalid):
    store, service, root = case
    expected = ready(case)
    path, action, command_id = str(root / 'alpha'), 'archive', 'A'
    if invalid == 'outside': path = str(root.parent / 'outside')
    if invalid == 'relative': path = 'alpha'
    if invalid == 'unknown': path = str(root / 'not-watched')
    if invalid == 'empty_id': command_id = ''
    if invalid == 'action': action = 'delete'
    if invalid == 'stale': store.save(replace(expected, markdown_theme='dark'))
    raw = store.path.read_bytes()
    with pytest.raises(SettingsError):
        service.execute(expected, action, path, command_id)
    assert store.path.read_bytes() == raw




@pytest.mark.parametrize('damage', ['version', 'pending', 'entries', 'receipts', 'root', 'missing_key'])
def test_req_vcs_050_malformed_fails_closed(case, damage):
    store, service, root = case
    ready(case)
    data = json.loads(store.path.read_text())
    meta = data['archive_v1']
    if damage == 'version': meta['version'] = 2
    if damage == 'pending': meta['pending'] = [{'path': str(root/'alpha'), 'name': '../alpha'}]
    if damage == 'entries': meta['entries'] = {str(root/'alpha'): 'beta'}
    if damage == 'receipts': meta['receipts'] = {'A': {'action': 'delete'}}
    if damage == 'root': meta['root'] = str(root.parent)
    if damage == 'missing_key': del meta['entries']
    store.path.write_text(json.dumps(data))
    raw = store.path.read_bytes()
    for operation in [lambda: service.load(), lambda: store.save(store.load()),
                      lambda: service.execute(store.load(), 'archive', str(root/'alpha'), 'A')]:
        with pytest.raises(SettingsError): operation()
        assert store.path.read_bytes() == raw


@pytest.mark.parametrize('alias_kind', ['entry', 'root'])
def test_req_vcs_050_retarget_alias_refuses(case, tmp_path, alias_kind):
    store, service, root = case
    other = tmp_path.resolve() / 'other'
    other.mkdir()
    if alias_kind == 'entry':
        (root/'alias').symlink_to(root/'alpha', target_is_directory=True)
        store.path.write_text(json.dumps({'rootdir':str(root),'repos':['alias']}))
        store.start()
    else:
        alias = tmp_path.resolve() / 'root-link'
        alias.symlink_to(root, target_is_directory=True)
        store.path.write_text(json.dumps({'rootdir':str(alias),'repos':['alpha','beta','ghost']}))
        store.start()
    prepared = ready(case)
    if alias_kind == 'entry':
        (root/'alias').unlink()
        (root/'alias').symlink_to(other, target_is_directory=True)
    else:
        alias.unlink()
        alias.symlink_to(other, target_is_directory=True)
    raw = store.path.read_bytes()
    with pytest.raises(SettingsError): service.execute(prepared, "archive", str(root/"alpha"), "A")
    assert store.path.read_bytes() == raw


def test_req_vcs_050_duplicate_alias_identity_refuses(case):
    store, service, root = case
    (root/'alias').symlink_to(root/'alpha', target_is_directory=True)
    raw = store.path.read_bytes()
    with pytest.raises(SettingsError):
        store.save(replace(store.load(), repos=store.load().repos+('alias',)))
    assert store.path.read_bytes() == raw


def child(store, expression):
    code = '''from vcs_lite.core.settings import SettingsStore
from vcs_lite.core.archive import ArchiveService
from pathlib import Path
import sys, os
s = SettingsStore(Path(sys.argv[1])); a = ArchiveService(s)
''' + expression
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['PYTHONPATH'] = str(Path(__file__).resolve().parents[2] / 'src')
    return subprocess.run([sys.executable, '-c', code, str(store.path)], env=env, capture_output=True, text=True)




@pytest.mark.parametrize('operation', ['command', 'addition'])
def test_req_vcs_052_failed_replace_is_atomic(case, monkeypatch, operation):
    store, service, root = case
    expected = ready(case)
    raw = store.path.read_bytes()
    def fail(*args): raise OSError('injected before replace')
    with monkeypatch.context() as patch:
        patch.setattr('vcs_lite.core.settings.os.replace', fail)
        with pytest.raises(SettingsError):
            if operation == 'command': service.execute(expected, 'archive', str(root/'alpha'), 'A')
            else: store.save(replace(expected, repos=expected.repos+('new',)))
    assert store.path.read_bytes() == raw
    assert not list(store.path.parent.glob('.settings-*.tmp'))
    if operation == 'command':
        assert service.execute(expected, 'archive', str(root/'alpha'), 'A').state == 'archived'
    else:
        saved = store.save(replace(expected, repos=expected.repos+('new',)))
        assert metadata(saved)['entries'][str(root/'new')] == 'new'


def test_req_vcs_051_process_lock_and_same_id_retry(case):
    store, service, root = case
    expected = ready(case)
    with store._locked():
        process = child(store, f'a.execute(s.load(), "archive", {str(root/"alpha")!r}, "A")')
        assert process.returncode != 0 and 'zajęte' in process.stderr
    process = child(store, f'a.execute(s.load(), "archive", {str(root/"alpha")!r}, "A")')
    assert process.returncode == 0, process.stderr
    raw = store.path.read_bytes()
    assert service.execute(expected, 'archive', str(root/'alpha'), 'A').replayed
    assert store.path.read_bytes() == raw




def test_req_vcs_051_retry_does_not_undo_restore(case):
    store, service, root = case
    expected = ready(case)
    path = str(root/'alpha')
    service.execute(expected, 'archive', path, 'A')
    restored = service.execute(store.load(), 'restore', path, 'B')
    historical = service.execute(restored.settings, 'archive', path, 'A')
    assert 'alpha' in historical.settings.repos
    assert path not in historical.settings.archived_repos
    assert historical.state == 'archived' and historical.replayed


def test_req_vcs_058_missing_configuration_refuses_command(tmp_path):
    from vcs_lite.core.archive import ArchiveService
    store = SettingsStore(tmp_path/'absent.json')
    with pytest.raises(SettingsError): ArchiveService(store).execute(store.load(), 'archive', str(tmp_path/'repo'), 'A')
    assert not store.path.exists()


def test_req_vcs_057_another_process_adds_catalog_without_undoing_archive(case):
    store, service, root = case
    expected = ready(case)
    service.execute(expected, 'archive', str(root/'beta'), 'A')
    process = child(store, "from dataclasses import replace\ns.save(replace(s.load(),repos=s.load().repos+('new',)))\nos._exit(23)")
    assert process.returncode == 23, process.stderr
    current = store.load()
    assert 'beta' not in current.repos and str(root/'beta') in current.archived_repos
    assert metadata(current)['entries'][str(root/'new')] == 'new'
    assert len(metadata(current)['receipts']) == 1
    raw = store.path.read_bytes()
    with pytest.raises(SettingsError): store.save(replace(expected, markdown_theme='dark'))
    assert store.path.read_bytes() == raw
