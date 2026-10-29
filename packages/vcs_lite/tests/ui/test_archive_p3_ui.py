"""Final P3 cohorts expose real model/UI commands; UI appearance is unchanged."""
import importlib.util
from pathlib import Path
import pytest
from test_main_window import root, world
from vcs_lite.app.model import AppModel
from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore, SettingsError
from vcs_lite.ui.main_window import MainWindow
from vcs_lite.ui.notes import NoteStore

spec = importlib.util.spec_from_file_location('p3_ui_procedure', Path(__file__).resolve().parents[2]/'docs/evidence/archive-trial/p3/procedure.py')
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)


@pytest.mark.parametrize('cohort', ['pilot', 'control'])
def test_at_vcs_081_final_cohort_ui_archive_restore_guard(root, world, tmp_path, cohort):
    cohorts = p3.create_fixture(tmp_path/'trial')
    assert p3.switch(cohorts)['ready']
    path = cohorts[cohort]
    store = SettingsStore(path)
    model = AppModel.from_settings(store.load(), git=world.git, worker=world.worker,
                                  confirm=lambda *args: True, save_settings=store.save,
                                  archive_service=ArchiveService(store))
    notes = NoteStore(path.parent/'notes')
    raw = notes.path(store.load().root_path/'alpha').read_bytes()
    window = MainWindow(root, model, notes_store=notes)
    chooser = window.open_settings()
    assert chooser.archive_button is not None
    chooser.archive_button.invoke()
    dialog = window.archive_dialog
    dialog.active_list.selection_set([text.split(' — ')[0] for text in dialog.active_list.get(0,'end')].index('alpha'))
    dialog.archive_button.invoke()
    assert 'alpha' not in model.repo_names
    dialog.archived_list.selection_set([text.split(' — ')[0] for text in dialog.archived_list.get(0,'end')].index('alpha'))
    dialog.restore_button.invoke()
    assert 'alpha' in model.repo_names
    with pytest.raises(SettingsError): model.set_repos([])
    assert notes.path(store.load().root_path/'alpha').read_bytes() == raw
    dialog.close()
