"""P0 observations on disposable settings; not acceptance tests for a future archive.

Run from the monorepo with PYTHONPATH=packages/vcs_lite/src.
All writes use TemporaryDirectory; no personal settings or repositories are read.
"""
import hashlib
import json
from pathlib import Path
import tempfile

from vcs_lite.app.model import AppModel
from vcs_lite.core.gitcli import GitCli
from vcs_lite.core.settings import Settings, SettingsError, SettingsStore
from vcs_lite.ui.notes import NoteStore


class NoWork:
    def submit(self, *args, **kwargs):
        raise AssertionError("This probe must not schedule Git operations")


def probe():
    with tempfile.TemporaryDirectory(prefix="vcs-archive-p0-") as directory:
        base = Path(directory)
        root = base / "repos"
        root.mkdir()
        settings = Settings(rootdir=str(root), repos=("missing",))
        store = SettingsStore(base / "settings.json")
        store.save(settings)
        notes = NoteStore(base / "notes")
        notes.write(root / "missing", "Preserve this note.\n")
        note_hash = hashlib.sha256(notes.path(root / "missing").read_bytes()).hexdigest()
        model = AppModel(settings, git=GitCli(), worker=NoWork(),
                         confirm=lambda *_: False, save_settings=store.save)
        before, error = model.repo_choices()
        assert error is None and [(c.name, c.missing) for c in before] == [("missing", True)]
        model.set_repos([])
        assert store.load().repos == () and model.repo_choices() == ([], None)
        assert hashlib.sha256(notes.path(root / "missing").read_bytes()).hexdigest() == note_hash

        # An explicitly hypothetical new field, not an implemented archive schema.
        payload = settings.to_dict() | {"trial_archive_metadata": {"missing": "archived"}}
        store.path.write_text(json.dumps(payload), encoding="utf-8")
        store.save(store.load())
        assert "trial_archive_metadata" not in json.loads(store.path.read_text())

        def fail_save(_):
            raise SettingsError("controlled save failure")

        model = AppModel(settings, git=GitCli(), worker=NoWork(),
                         confirm=lambda *_: False, save_settings=fail_save)
        try:
            model.set_repos([])
        except SettingsError as exc:
            assert str(exc) == "controlled save failure"
        else:
            raise AssertionError("Save failure was not propagated")
        # Private state read deliberately: observe the inconsistency, do not repair it here.
        assert model._settings.repos == () and model.repo_names == ["missing"]
        return {
            "kind": "baseline_observations_not_archive_acceptance",
            "missing_entry_forgotten_after_deselect": True,
            "note_bytes_preserved_after_deselect": True,
            "hypothetical_unknown_metadata_dropped_on_roundtrip": True,
            "controlled_save_failure_leaves_model_settings_and_views_inconsistent": True,
            "production_code_changed": False,
            "personal_data_used": False,
        }


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
