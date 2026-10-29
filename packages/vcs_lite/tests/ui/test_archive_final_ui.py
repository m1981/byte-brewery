"""P4 availability and imported P3 cohorts through existing widgets."""
from dataclasses import replace
import pytest
from test_main_window import root, world
from test_archive_dialog import setup_trial
from archive_fixtures import p3_data, p3_store
from vcs_lite.app.model import AppModel
from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsError
from vcs_lite.ui.main_window import MainWindow
from vcs_lite.ui.notes import NoteStore


def test_at_vcs_082_new_config_exposes_archive_without_setup(root, world, tmp_path):
    store, service, model = setup_trial(world, tmp_path)
    window = MainWindow(root, model)
    dialog = window.open_settings()
    assert dialog.archive_button is not None
    dialog.archive_button.invoke()
    assert window.archive_dialog is not None
    window.archive_dialog.close()


@pytest.mark.parametrize('cohort', ['pilot','control'])
def test_at_vcs_083_imported_p3_ui_keeps_notes_and_receipts(root, world, tmp_path, cohort):
    world.repo('alpha')
    folder = tmp_path/cohort; folder.mkdir()
    store = p3_store(folder, p3_data(world.root))
    initial = store.start()
    service = ArchiveService(store)
    model = AppModel.from_settings(initial, git=world.git, worker=world.worker,
                                  confirm=lambda *_: True, save_settings=store.save, archive_service=service)
    notes = NoteStore(folder/'notes'); target = world.root/'alpha'
    notes.write(target, 'P4 note\n'); before = notes.path(target).read_bytes()
    window = MainWindow(root, model, notes_store=notes)
    dialog = window.open_archive()
    dialog.active_list.selection_set(0); dialog.archive_button.invoke()
    assert 'alpha' not in model.repo_names
    items = [text.split(' — ')[0] for text in dialog.archived_list.get(0,'end')]
    dialog.archived_list.selection_set(items.index('alpha')); dialog.restore_button.invoke()
    assert 'alpha' in model.repo_names
    with pytest.raises(SettingsError): model.set_repos([])
    raw = store.path.read_bytes()
    result = model.archive_command('archive', str(target), 'A')
    assert result.replayed and 'alpha' in model.repo_names
    assert store.path.read_bytes() == raw and notes.path(target).read_bytes() == before
    dialog.close()
