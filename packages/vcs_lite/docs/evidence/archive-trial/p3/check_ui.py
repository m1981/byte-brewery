"""Actual composition root and buttons on an explicit copy of a P3 cohort."""
import json
from pathlib import Path
import sys
from vcs_lite.ui.main import build
from vcs_lite.ui.main_window import MainWindow
from vcs_lite.core.settings import SettingsError, SettingsStore
from procedure import digest


def check(path):
    notes={str(p):digest(p) for p in (path.parent/'notes').glob('*')}
    root,model,pump=build(path)
    try:
        root.update()
        window=next(w for w in root.winfo_children() if isinstance(w,MainWindow))
        chooser=window.open_settings()
        assert chooser.archive_button is not None
        chooser.archive_button.invoke()
        dialog=window.archive_dialog
        active=list(dialog.active_list.get(0,'end'))
        dialog.active_list.selection_set(active.index('alpha'))
        dialog.archive_button.invoke()
        assert 'alpha' not in model.repo_names
        archived=list(dialog.archived_list.get(0,'end'))
        dialog.archived_list.selection_set(archived.index('alpha'))
        dialog.restore_button.invoke()
        assert 'alpha' in model.repo_names
        raw=path.read_bytes()
        try:model.set_repos([])
        except SettingsError:pass
        else:raise AssertionError('legacy model entry accepted removal')
        assert path.read_bytes()==raw
        assert notes=={str(p):digest(p) for p in (path.parent/'notes').glob('*')}
        assert SettingsStore(path).load().archive_enabled
        dialog.close()
        return {'settings':str(path),'archive_restore':True,'legacy_refused':True,'notes_preserved':True,
                'actual_composition_root':True,'manual_visual_acceptance':False}
    finally:root.destroy()


if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
