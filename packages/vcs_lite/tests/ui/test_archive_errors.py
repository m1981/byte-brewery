"""Existing UI must surface guarded settings failures, without closing or false success."""
import pytest
from test_main_window import root, world  # noqa: F401
from vcs_lite.core.settings import SettingsError
from vcs_lite.ui.main_window import MainWindow


def fail(_):
    raise SettingsError('controlled save refusal')


def test_req_vcs_049_repository_dialog_reports_failure_and_stays_open(root, world, monkeypatch):
    world.repo('alpha'); world.repo('beta')
    model = world.start('alpha')
    model._save_settings = fail
    errors = []
    monkeypatch.setattr('tkinter.messagebox.showerror', lambda *args, **kwargs: errors.append(args))
    window = MainWindow(root, model)
    dialog = window.open_settings()
    dict(dialog.checks)['beta'].set(True)
    dialog.save()
    assert dialog.winfo_exists() and model.repo_names == ['alpha']
    assert dict(dialog.checks)['alpha'].get() is True
    assert dict(dialog.checks)['beta'].get() is False
    assert len(errors) == 1 and 'controlled save refusal' in errors[0][1]
    dialog.cancel()


@pytest.mark.parametrize('control', ['view', 'theme', 'height'])
def test_req_vcs_049_failed_preference_save_restores_controls(root, world, monkeypatch, control):
    model = world.start()
    model._save_settings = fail
    errors = []
    monkeypatch.setattr('tkinter.messagebox.showerror', lambda *args, **kwargs: errors.append(args))
    window = MainWindow(root, model)
    if control == 'view':
        window.list_view.set('project')
        window.view_switch.set('project')
        window.set_list_view('project')
        assert window.list_view.get() == window.view_switch.value == model.list_view == 'changes'
    elif control == 'theme':
        window.markdown_theme.set('dark')
        window._markdown_theme_chosen()
        assert window.markdown_theme.get() == model.markdown_theme == 'system'
    else:
        placed = []
        monkeypatch.setattr(window.split, 'sash_place', lambda *args: placed.append(args))
        monkeypatch.setattr(window.split, 'winfo_ismapped', lambda: True)
        window.history_dragged(300, total=800)
        assert model.history_height == 240
        assert placed == [(0, 0, 800 - 240 - 6)]
    assert len(errors) == 1 and 'controlled save refusal' in errors[0][1]
