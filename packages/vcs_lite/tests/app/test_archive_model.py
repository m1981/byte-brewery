"""Model transaction and callback contract for the B1 compatibility release."""
from dataclasses import replace
import pytest
from fakes import ManualWorker
from vcs_lite.app.model import AppModel, STAGE
from vcs_lite.core.gitcli import GitCli, GitResult
from vcs_lite.core.settings import Settings, SettingsError, SettingsStore


def make_model(settings, save=lambda _: None):
    return AppModel(settings, git=GitCli(), worker=ManualWorker(), confirm=lambda *_: False, save_settings=save)


@pytest.mark.parametrize('operation', ['repos', 'list_view', 'markdown_theme', 'history_height'])
def test_at_vcs_074_failed_save_leaves_model_and_selection_unchanged(operation):
    def fail(_):
        raise SettingsError('controlled failure')
    initial = Settings(repos=('ghost',))
    model = make_model(initial, fail)
    model.selected = 'ghost'
    notifications = []
    model.subscribe(lambda: notifications.append(True))
    with pytest.raises(SettingsError):
        if operation == 'repos':
            model.set_repos([])
        else:
            setattr(model, operation, {'list_view': 'project', 'markdown_theme': 'dark', 'history_height': 300}[operation])
    assert model._settings == initial
    assert model.repo_names == ['ghost'] and model.selected == 'ghost'
    assert notifications == []


@pytest.mark.parametrize('readd', [False, True])
def test_req_vcs_049_delayed_git_callback_cannot_continue_removed_view(readd):
    model = make_model(Settings(repos=('ghost',)))
    view = model.view('ghost')
    continued = []
    # Directly controlled job completion; no timing sleeps or actual Git writes.
    model._run(view, STAGE, lambda: GitResult((), 0, b'', b''), on_success=lambda: continued.append(True))
    model.set_repos([])
    if readd:
        model.set_repos(['ghost'])
    worker = model._worker
    worker.step()
    assert continued == []
    assert worker.queued == []
    if readd:
        assert model.view('ghost') is not view
        assert model.view('ghost').refreshes == 0


def test_req_vcs_049_model_guards_legacy_entry_without_persistent_adapter(tmp_path):
    data = Settings(rootdir=str(tmp_path), repos=('alpha',)).to_dict()
    data.update(schema_version=2, delete_retired=True, archive_enabled=False, archived_repos=[str(tmp_path/'ghost')])
    model = make_model(Settings.from_dict(data))
    assert model.repo_names == ['alpha']
    for names in ([], ['alpha', 'ghost']):
        with pytest.raises(SettingsError):
            model.set_repos(names)
    assert model.repo_names == ['alpha']


def test_req_vcs_048_model_uses_updated_token_after_every_successful_write(tmp_path):
    store = SettingsStore(tmp_path/'settings.json')
    model = make_model(store.load(), store.save)
    model.markdown_theme = 'dark'
    model.list_view = 'project'
    model.history_height = 300
    assert store.load().history_height == 300
    assert model._settings.revision == store.load().revision


@pytest.mark.parametrize('readd', [False, True])
def test_req_vcs_049_diff_callback_only_refreshes_its_original_view(readd):
    model = make_model(Settings(repos=('ghost',)))
    old = model.view('ghost')
    model.set_repos([])
    if readd:
        model.set_repos(['ghost'])
        model._worker.settle()
    queued = list(model._worker.queued)
    model._pages._on_compared(old)
    assert model._worker.queued == queued
