"""B1 contract observations, using real JSON files and independent OS processes."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from vcs_lite.core.settings import Settings, SettingsError, SettingsStore


def version_two(tmp_path, **changes):
    data = {"schema_version": 2, "generation": 7, "rootdir": str(tmp_path / "repos"),
            "repos": ["alpha"], "archived_repos": [str(tmp_path / "repos" / "ghost")],
            "delete_retired": True, "archive_enabled": False,
            "migration": {"completed": ["alpha"]}, "receipts": {"A": {"result": "archived"}}}
    return data | changes


def fixture_store(tmp_path, **changes):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(version_two(tmp_path, **changes)))
    return SettingsStore(path)


def test_at_vcs_071_legacy_read_is_read_only_and_first_write_upgrades(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"repos": ["alpha"], "rootdir": "/projects"}')
    before = path.read_bytes()
    store = SettingsStore(path)
    snapshot = store.load()
    assert path.read_bytes() == before
    saved = store.save(replace(snapshot, markdown_theme="dark"))
    data = json.loads(path.read_text())
    assert data.get("schema_version") == 2
    assert data["generation"] == 1 and data["repos"] == ["alpha"]
    assert saved == store.load() and saved.revision == store.load().revision


@pytest.mark.parametrize("change", [{"markdown_theme": "dark"}, {"list_view": "project"}, {"history_height": 310}])
def test_at_vcs_071_preferences_preserve_archive_and_future_metadata(tmp_path, change):
    store = fixture_store(tmp_path)
    before = json.loads(store.path.read_text())
    store.save(replace(store.load(), **change))
    after = json.loads(store.path.read_text())
    for key in ("archived_repos", "delete_retired", "archive_enabled", "migration", "receipts"):
        assert after.get(key) == before[key], key
    assert after["generation"] == 8 and after["repos"] == ["alpha"]


@pytest.mark.parametrize("change", [
    {"schema_version": 3}, {"schema_version": True}, {"generation": True}, {"generation": -1},
    {"delete_retired": "true"}, {"archive_enabled": 1}, {"archived_repos": ["relative"]},
    {"archived_repos": ["/ghost", "/ghost"]}, {"delete_retired": False},
    {"repos": ["../escape"]}, {"repos": ["alpha", "alpha"]},
])
def test_req_vcs_047_invalid_state_is_rejected_without_rewriting(tmp_path, change):
    store = fixture_store(tmp_path, **change)
    before = store.path.read_bytes()
    with pytest.raises(SettingsError):
        store.load()
    assert store.path.read_bytes() == before


def test_req_vcs_047_active_and_archived_are_disjoint(tmp_path):
    store = fixture_store(tmp_path, archived_repos=[str(tmp_path / "repos" / "alpha")])
    with pytest.raises(SettingsError):
        store.load()


def test_at_vcs_072_stale_snapshot_cannot_overwrite_newer_preferences(tmp_path):
    store = fixture_store(tmp_path)
    a, b = store.load(), SettingsStore(store.path).load()
    store.save(replace(a, markdown_theme="dark"))
    before = store.path.read_bytes()
    with pytest.raises(SettingsError, match="[Oo]dczyt|[Oo]twórz"):
        SettingsStore(store.path).save(replace(b, list_view="project"))
    assert store.path.read_bytes() == before


def test_req_vcs_048_deleted_file_does_not_allow_stale_snapshot_to_recreate_it(tmp_path):
    store = fixture_store(tmp_path)
    old = store.load()
    store.path.unlink()
    with pytest.raises(SettingsError):
        store.save(old)
    assert not store.path.exists()


def test_req_vcs_048_replace_failure_keeps_bytes_and_allows_retry(tmp_path, monkeypatch):
    store = fixture_store(tmp_path)
    old = store.load()
    before = store.path.read_bytes()
    real = os.replace
    def fail(*_):
        raise OSError("controlled replace failure")
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(SettingsError, match="controlled replace failure"):
        store.save(replace(old, markdown_theme="dark"))
    assert store.path.read_bytes() == before
    assert not list(tmp_path.glob('.settings-*.tmp'))
    monkeypatch.setattr(os, "replace", real)
    store.save(replace(old, markdown_theme="dark"))
    assert store.load().markdown_theme == "dark"


CHILD = '''
import fcntl, sys
from pathlib import Path
from dataclasses import replace
from vcs_lite.core.settings import SettingsStore, SettingsError
path = Path(sys.argv[1])
store = SettingsStore(path)
if sys.argv[2] == 'lock':
    lock = open(str(path) + '.lock', 'a+b')
    fcntl.flock(lock, fcntl.LOCK_EX)
else:
    old = store.load()
print('ready', flush=True)
sys.stdin.readline()
if sys.argv[2] != 'lock':
    try:
        store.save(replace(old, markdown_theme='light'))
    except SettingsError:
        print('rejected', flush=True)
    else:
        print('saved', flush=True)
'''


def child(store, mode):
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2] / "src")}
    return subprocess.Popen([sys.executable, "-c", CHILD, str(store.path), mode],
                            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


@pytest.mark.parametrize('existing', [True, False])
def test_req_vcs_048_other_process_cannot_commit_stale_read(tmp_path, existing):
    store = fixture_store(tmp_path) if existing else SettingsStore(tmp_path/'settings.json')
    proc = child(store, 'stale')
    try:
        assert proc.stdout.readline().strip() == 'ready'
        store.save(replace(store.load(), markdown_theme='dark'))
        out, err = proc.communicate('\n', timeout=10)
        assert proc.returncode == 0, err
        assert out.strip() == 'rejected'
        assert store.load().markdown_theme == 'dark'
        store.save(replace(store.load(), markdown_theme='light'))
        assert store.load().markdown_theme == 'light'
    finally:
        if proc.poll() is None:
            proc.kill(); proc.communicate()


def test_req_vcs_048_busy_lock_from_other_process_fails_without_write(tmp_path):
    store = fixture_store(tmp_path)
    proc = child(store, 'lock')
    try:
        assert proc.stdout.readline().strip() == 'ready'
        before = store.path.read_bytes()
        started = time.monotonic()
        with pytest.raises(SettingsError, match="[Zz]ajęt"):
            store.save(replace(store.load(), markdown_theme='dark'))
        assert time.monotonic() - started < 1.0
        assert store.path.read_bytes() == before
    finally:
        proc.communicate('\n', timeout=10)


def test_at_vcs_073_removal_after_policy_is_refused_even_with_flag_off(tmp_path):
    store = fixture_store(tmp_path)
    before = store.path.read_bytes()
    with pytest.raises(SettingsError, match="[Aa]rchiw"):
        store.save(replace(store.load(), repos=()))
    assert store.path.read_bytes() == before


def test_req_vcs_049_archived_item_cannot_be_added_by_legacy_choice(tmp_path):
    store = fixture_store(tmp_path)
    with pytest.raises(SettingsError):
        store.save(replace(store.load(), repos=('alpha', 'ghost')))


@pytest.mark.parametrize('change', [
    {'delete_retired': False}, {'archived_repos': ()}, {'archive_enabled': True},
    {'rootdir': '/different'}, {'extra_json': '{}'},
])
def test_req_vcs_049_preferences_cannot_change_protected_metadata(tmp_path, change):
    store = fixture_store(tmp_path)
    before = store.path.read_bytes()
    with pytest.raises(SettingsError):
        store.save(replace(store.load(), **change))
    assert store.path.read_bytes() == before


def test_req_vcs_049_activation_serializes_with_requests_from_before_cutoff(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.save(Settings(repos=('ghost',)))
    before = store.load()
    store.save(replace(before, repos=()))  # legacy forget remains valid before cutoff
    restored = store.save(replace(store.load(), repos=('ghost',)))
    active = store.activate_archive_policy(restored)
    assert active.delete_retired and not active.archive_enabled
    with pytest.raises(SettingsError):
        store.save(replace(restored, repos=()))
    with pytest.raises(SettingsError):
        store.save(replace(store.load(), repos=()))
    assert store.load().repos == ('ghost',)


def test_req_vcs_049_disabling_exposure_preserves_retirement_and_archive(tmp_path):
    store = fixture_store(tmp_path, archive_enabled=True)
    before = store.load()
    after = store.disable_archive_exposure(before)
    assert not after.archive_enabled and after.delete_retired
    assert after.archived_repos == before.archived_repos and after.extra_json == before.extra_json
    with pytest.raises(SettingsError):
        store.save(replace(after, repos=()))


def test_req_vcs_048_two_creators_of_missing_file_cannot_overwrite_each_other(tmp_path):
    store = SettingsStore(tmp_path/'settings.json')
    a, b = store.load(), SettingsStore(store.path).load()
    store.save(replace(a, repos=('alpha',)))
    with pytest.raises(SettingsError):
        store.save(replace(b, repos=('beta',)))
    fresh = store.load()
    store.save(replace(fresh, repos=('alpha', 'beta')))
    assert store.load().repos == ('alpha', 'beta')


@pytest.mark.parametrize('missing', ['rootdir', 'repos', 'generation', 'delete_retired', 'archive_enabled', 'archived_repos'])
def test_req_vcs_047_schema_two_requires_complete_contract(tmp_path, missing):
    data = version_two(tmp_path)
    del data[missing]
    path = tmp_path/'settings.json'
    path.write_text(json.dumps(data))
    with pytest.raises(SettingsError):
        SettingsStore(path).load()


def test_req_vcs_048_revision_detects_changed_bytes_even_without_generation_change(tmp_path):
    store = fixture_store(tmp_path)
    snapshot = store.load()
    store.path.write_bytes(store.path.read_bytes() + b'\n')
    before = store.path.read_bytes()
    with pytest.raises(SettingsError):
        store.save(replace(snapshot, markdown_theme='dark'))
    assert store.path.read_bytes() == before
