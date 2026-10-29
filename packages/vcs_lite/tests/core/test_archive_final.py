"""Final P4 behavior: independent input data and public persistence/command boundaries."""
from dataclasses import replace
import json
from pathlib import Path

import pytest

from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import Settings, SettingsError, SettingsStore


from archive_fixtures import p3_data, p3_store


def test_at_vcs_082_first_save_creates_final_catalog_and_restart(tmp_path):
    store = SettingsStore(tmp_path/'settings.json')
    initial = store.load()
    assert not store.path.exists()
    store.save(replace(initial, rootdir=str(tmp_path/'repos'), repos=('alpha','missing')))
    data = json.loads(store.path.read_text())
    assert data['schema_version'] == 3
    assert {'archive_enabled','delete_retired'}.isdisjoint(data)
    assert data['archive_v1']['entries'] == {str(tmp_path/'repos'/n):n for n in ('alpha','missing')}
    archive = ArchiveService(SettingsStore(store.path))
    removed = archive.execute(archive.load(), 'archive', str(tmp_path/'repos'/'missing'), 'A')
    restarted = ArchiveService(SettingsStore(store.path))
    restored = restarted.execute(restarted.load(), 'restore', str(tmp_path/'repos'/'missing'), 'B')
    assert restored.settings.repos == ('alpha','missing')
    assert removed.state == 'archived' and restored.state == 'active'


def test_at_vcs_083_completed_p3_preserves_data_receipts_and_notes(tmp_path):
    store = p3_store(tmp_path)
    note = tmp_path/'note.md'; note.write_bytes(b'notes unchanged\n')
    before = json.loads(store.path.read_text()); raw = store.path.read_bytes()
    read = store.load()
    assert store.path.read_bytes() == raw
    saved = store.save(read)
    after = json.loads(store.path.read_text())
    assert after['schema_version'] == 3
    assert {'archive_enabled','delete_retired'}.isdisjoint(after)
    for key in before.keys() - {'schema_version','generation','archive_enabled','delete_retired'}:
        assert after[key] == before[key], key
    assert after['generation'] == before['generation'] + 1
    archive = ArchiveService(store)
    raw = store.path.read_bytes()
    replay = archive.execute(saved, 'archive', str(tmp_path/'repos'/'alpha'), 'A')
    assert replay.replayed and replay.state == 'archived' and 'alpha' in replay.settings.repos
    assert store.path.read_bytes() == raw and note.read_bytes() == b'notes unchanged\n'


@pytest.mark.parametrize('damage', ['off','retired','pending','missing_entry','extra_entry','missing_meta','receipt'])
def test_at_vcs_083_incomplete_p3_is_rejected_read_only(tmp_path, damage):
    data = p3_data(tmp_path/'repos')
    if damage == 'off': data['archive_enabled'] = False
    if damage == 'retired': data['delete_retired'] = False
    if damage == 'pending': data['archive_v1']['pending'] = [{'name':'alpha','path':str(tmp_path/'repos'/'alpha')}]
    if damage == 'missing_entry': data['archive_v1']['entries'].pop(str(tmp_path/'repos'/'missing'))
    if damage == 'extra_entry': data['archive_v1']['entries'][str(tmp_path/'repos'/'extra')] = 'extra'
    if damage == 'missing_meta': del data['archive_v1']
    if damage == 'receipt': data['archive_v1']['receipts']['A']['generation'] = 100
    store = p3_store(tmp_path, data); raw = store.path.read_bytes()
    with pytest.raises(SettingsError): store.load()
    assert store.path.read_bytes() == raw


def test_at_vcs_084_legacy_forget_is_always_refused(tmp_path):
    store = SettingsStore(tmp_path/'settings.json')
    store.path.write_text(json.dumps({'rootdir':str(tmp_path/'repos'), 'repos':['alpha']}))
    before = store.path.read_bytes()
    with pytest.raises(SettingsError, match='[Aa]rchiw'):
        store.save(replace(store.load(), repos=()))
    assert store.path.read_bytes() == before


def test_req_vcs_057_addition_updates_catalog_in_same_commit(tmp_path):
    store = p3_store(tmp_path)
    current = store.save(store.load())
    store.save(replace(current, repos=current.repos + ('new',)))
    data = json.loads(store.path.read_text())
    assert data['archive_v1']['entries'][str(tmp_path/'repos'/'new')] == 'new'
    assert data['archive_v1']['pending'] == []
    assert data['archive_v1']['receipts'] == p3_data(tmp_path/'repos')['archive_v1']['receipts']


def test_at_vcs_085_p3_import_failure_and_stale_preserve_bytes(tmp_path, monkeypatch):
    store = p3_store(tmp_path); snapshot = store.load(); raw = store.path.read_bytes()
    original = store._write_atomically
    def fail(payload): raise OSError('controlled import failure')
    monkeypatch.setattr(store, '_write_atomically', fail)
    with pytest.raises(SettingsError, match='controlled import failure'): store.save(snapshot)
    assert store.path.read_bytes() == raw
    monkeypatch.setattr(store, '_write_atomically', original)
    store.save(snapshot); raw = store.path.read_bytes()
    with pytest.raises(SettingsError): store.save(replace(snapshot, markdown_theme='light'))
    assert store.path.read_bytes() == raw


@pytest.mark.parametrize('flag', ['archive_enabled','delete_retired'])
@pytest.mark.parametrize('value', [False, True])
def test_req_vcs_058_final_format_rejects_reintroduced_flags(tmp_path, flag, value):
    store = p3_store(tmp_path); store.save(store.load())
    data = json.loads(store.path.read_text()); data[flag] = value
    store.path.write_text(json.dumps(data)); raw = store.path.read_bytes()
    with pytest.raises(SettingsError): store.load()
    assert store.path.read_bytes() == raw


def test_req_vcs_057_start_is_explicit_and_idempotent(tmp_path, monkeypatch):
    store = SettingsStore(tmp_path/'new.json')
    assert store.load().revision is None and not store.path.exists()
    original = store._write_atomically
    def fail(payload): raise OSError('controlled first start')
    monkeypatch.setattr(store, '_write_atomically', fail)
    with pytest.raises(SettingsError, match='controlled first start'): store.start()
    assert not store.path.exists()
    monkeypatch.setattr(store, '_write_atomically', original)
    current = store.start(); raw = store.path.read_bytes()
    assert current.source_schema == 3
    assert ArchiveService(store).rows(current) == ([], [])
    assert store.start().revision == current.revision and store.path.read_bytes() == raw


@pytest.mark.parametrize('change', [{'markdown_theme':'light'},{'list_view':'folders'},{'history_height':444}])
def test_req_vcs_058_final_preferences_preserve_archive_receipts(tmp_path, change):
    store = p3_store(tmp_path); store.start()
    original = json.loads(store.path.read_text())
    store.save(replace(store.load(), **change))
    actual = json.loads(store.path.read_text())
    for key in ('rootdir','repos','archived_repos','archive_v1','extension'):
        assert actual[key] == original[key]


@pytest.mark.parametrize('damage', ['missing_metadata','missing_entry','pending','receipt'])
def test_req_vcs_058_final_metadata_damage_refuses_without_repair(tmp_path, damage):
    store = p3_store(tmp_path); store.start()
    data = json.loads(store.path.read_text())
    if damage == 'missing_metadata': del data['archive_v1']
    if damage == 'missing_entry': data['archive_v1']['entries'].pop(str(tmp_path/'repos'/'missing'))
    if damage == 'pending': data['archive_v1']['pending'] = [{'path':str(tmp_path/'repos'/'missing'),'name':'missing'}]
    if damage == 'receipt': data['archive_v1']['receipts']['A']['path'] = str(tmp_path/'foreign')
    store.path.write_text(json.dumps(data)); raw = store.path.read_bytes()
    with pytest.raises(SettingsError): store.start()
    assert store.path.read_bytes() == raw
