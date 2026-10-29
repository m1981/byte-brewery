"""Open the actual composition root on fresh demo files; inspect geometry and cohort entry."""
import json
from pathlib import Path
import sys

from vcs_lite.ui.main import build
from vcs_lite.ui.main_window import MainWindow


def main(path):
    root, model, pump = build(Path(path))
    root.update()
    window = next(w for w in root.winfo_children() if isinstance(w, MainWindow))
    chooser = window.open_settings()
    root.update()
    exposed = chooser.archive_button is not None
    assert exposed == model.archive_enabled
    result = {'settings': str(path), 'enabled': model.archive_enabled, 'entry_exposed': exposed,
              'manual_visual_acceptance': False}
    if exposed:
        chooser.archive_button.invoke()
        root.update()
        dialog = window.archive_dialog
        for widget in (dialog.archive_button, dialog.restore_button, dialog.retry_button, dialog.refresh_button):
            assert widget.winfo_width() > 0 and widget.winfo_height() > 0
            assert widget.winfo_rootx() >= dialog.winfo_rootx()
            assert widget.winfo_rootx()+widget.winfo_width() <= dialog.winfo_rootx()+dialog.winfo_width()
            assert widget.winfo_rooty()+widget.winfo_height() <= dialog.winfo_rooty()+dialog.winfo_height()
        result.update(active=dialog.active_list.get(0, 'end'), archived=dialog.archived_list.get(0, 'end'),
                      dialog_size=[dialog.winfo_width(), dialog.winfo_height()], buttons_within_window=True)
        dialog.close()
    else: chooser.cancel()
    root.destroy()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__': main(sys.argv[1])
