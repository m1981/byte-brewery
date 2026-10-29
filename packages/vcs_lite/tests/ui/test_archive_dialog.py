from dataclasses import replace
import pytest

from test_main_window import root, world
from vcs_lite.app.model import AppModel
from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore, SettingsError
from vcs_lite.ui.main_window import MainWindow
from vcs_lite.ui.notes import NoteStore


def setup_trial(world, tmp_path, enabled=True):
    world.repo('alpha')
    store = SettingsStore(tmp_path / 'config' / 'settings.json')
    store.save(replace(store.load(), rootdir=str(world.root.resolve()), repos=('alpha', 'ghost')))
    service = ArchiveService(store)
    prepared = service.prepare(store.load())
    if enabled: service.enable(prepared)
    model = AppModel.from_settings(store.load(), git=world.git, worker=world.worker,
                                  confirm=lambda *args: True, save_settings=store.save, archive_service=service)
    return store, service, model


def test_at_vcs_078_archive_restore_lists_note_and_legacy_guard(root, world, tmp_path):
    store, service, model = setup_trial(world, tmp_path)
    notes = NoteStore(tmp_path / 'notes')
    path = world.root.resolve() / 'alpha'
    notes.write(path, 'moja notatka\n')
    raw = notes.path(path).read_bytes()
    window = MainWindow(root, model, notes_store=notes)
    model.select('alpha')
    old = model.view('alpha')
    chooser = window.open_settings()
    chooser.archive_button.invoke()
    dialog = window.archive_dialog
    assert not chooser.winfo_exists()
    assert dialog.active_list.get(0, 'end') == ('alpha', 'ghost — niedostępne')
    dialog.active_list.selection_set(0)
    dialog.archive_button.invoke()
    assert model.repo_names == ['ghost'] and model.selected is None
    assert dialog.archived_list.get(0, 'end') == ('alpha',)
    choices, error = model.repo_choices()
    assert 'alpha' not in [choice.name for choice in choices]
    with pytest.raises(SettingsError): model.set_repos(['ghost', 'alpha'])
    dialog.archived_list.selection_set(0)
    dialog.restore_button.invoke()
    assert model.repo_names == ['ghost', 'alpha']
    assert model.view('alpha') is not old
    assert notes.path(path).read_bytes() == raw
    dialog.close()
    assert window.archive_dialog is None


def test_req_vcs_053_lost_ack_retry_same_id_reads_current_state(root, world, tmp_path, monkeypatch):
    store, service, model = setup_trial(world, tmp_path)
    window = MainWindow(root, model)
    dialog = window.open_archive()
    original = service.execute
    seen = []
    def lost_ack(expected, action, path, command_id):
        seen.append(command_id)
        result = original(expected, action, path, command_id)
        raise SettingsError('utracone potwierdzenie')
    monkeypatch.setattr(service, 'execute', lost_ack)
    dialog.active_list.selection_set(0)
    dialog.archive_button.invoke()
    assert model.repo_names == ['alpha', 'ghost']
    assert 'Nie potwierdzono' in dialog.status.cget('text')
    pending_id = dialog.pending[2]
    assert pending_id == seen[0]
    # Another actor restores before this window gets its acknowledgement.
    original(store.load(), 'restore', str(world.root.resolve()/'alpha'), 'B')
    def retry(expected, action, path, command_id):
        seen.append(command_id)
        return original(expected, action, path, command_id)
    monkeypatch.setattr(service, 'execute', retry)
    raw = store.path.read_bytes()
    dialog.retry_button.invoke()
    assert seen == [pending_id, pending_id]
    assert 'alpha' in model.repo_names and dialog.archived_list.size() == 0
    assert 'było już wykonane' in dialog.status.cget('text')
    assert store.path.read_bytes() == raw
    assert dialog.pending is None
    dialog.close()


def test_req_vcs_053_reload_after_failure_and_flag_off(root, world, tmp_path, monkeypatch):
    store, service, model = setup_trial(world, tmp_path)
    window = MainWindow(root, model)
    dialog = window.open_archive()
    original = store._write_atomically
    def fail(payload): raise OSError('disk full')
    monkeypatch.setattr(store, '_write_atomically', fail)
    dialog.active_list.selection_set(0)
    dialog.archive_button.invoke()
    assert model.repo_names == ['alpha', 'ghost']
    pending_id = dialog.pending[2]
    monkeypatch.setattr(store, '_write_atomically', original)
    store.disable_archive_exposure(store.load())
    dialog.retry_button.invoke()
    assert dialog.pending[2] == pending_id
    assert 'zmieniły się' in dialog.status.cget('text')
    assert store.load().repos == ('alpha', 'ghost')
    current = store.load()
    store.save(replace(current, list_view='folders', markdown_theme='dark'))
    dialog.refresh_button.invoke()
    assert model.list_view == window.list_view.get() == 'folders'
    assert model.markdown_theme == window.markdown_theme.get() == 'dark'
    assert str(dialog.archive_button.cget('state')) == 'disabled'
    assert str(dialog.restore_button.cget('state')) == 'disabled'
    assert model.repo_names == ['alpha', 'ghost']
    dialog.retry_button.invoke()
    assert 'wyłączona' in dialog.status.cget('text')
    dialog.close()


def test_req_vcs_053_control_has_no_archive_entry(root, world, tmp_path):
    store, service, model = setup_trial(world, tmp_path, enabled=False)
    window = MainWindow(root, model)
    dialog = window.open_settings()
    assert dialog.archive_button is None
    dialog.cancel()


def test_req_vcs_053_changed_target_gets_new_id(root, world, tmp_path, monkeypatch):
    store, service, model = setup_trial(world, tmp_path)
    dialog = MainWindow(root, model).open_archive()
    ids = []
    def fail(expected, action, path, command_id):
        ids.append(command_id)
        raise SettingsError('no acknowledgement')
    monkeypatch.setattr(service, 'execute', fail)
    dialog.active_list.selection_set(0)
    dialog.archive_button.invoke()
    dialog.active_list.selection_clear(0, 'end')
    dialog.active_list.selection_set(1)
    dialog.archive_button.invoke()
    assert len(ids) == 2 and ids[0] != ids[1]
    dialog.close()


@pytest.mark.parametrize('route', ['reload', 'replay'])
def test_req_vcs_053_adopting_project_view_reads_existing_repository(root, world, tmp_path, route):
    store, service, model = setup_trial(world, tmp_path)
    window = MainWindow(root, model)
    model.select('alpha')
    world.worker.settle()
    assert model.project_files() == []
    if route == 'replay':
        model.archive_command('archive', str(world.root.resolve()/'ghost'), 'A')
    store.save(replace(store.load(), list_view='project'))
    if route == 'replay':
        model.archive_command('archive', str(world.root.resolve()/'ghost'), 'A')
    else:
        model.reload_archive_settings()
    world.worker.settle()
    assert model.list_view == window.list_view.get() == 'project'
    assert [entry.path for entry in model.project_files()] == ['README.md']


def test_req_vcs_053_reload_synchronizes_history_height(root, world, tmp_path):
    store, service, model = setup_trial(world, tmp_path)
    window = MainWindow(root, model)
    store.save(replace(store.load(), history_height=320))
    model.reload_archive_settings()
    assert model.history_height == 320
    assert int(window.split.panecget(window.history, 'height')) == 320
