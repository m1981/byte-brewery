"""Actual P4 composition root and restart on an explicitly supplied isolated settings file."""
from pathlib import Path
import json
import sys
import subprocess
from vcs_lite.ui.main import build
from vcs_lite.ui.main_window import MainWindow
from vcs_lite.core.settings import SettingsStore

path=Path(sys.argv[1])
root,model,pump=build(path); root.withdraw()
if not model.repo_names: model.set_repos(['ghost'])
name=model.repo_names[0]; target=str(model._settings.repo_path(name).resolve())
window=next(child for child in root.winfo_children() if isinstance(child,MainWindow))
chooser=window.open_settings(); assert chooser.archive_button is not None
chooser.archive_button.invoke(); dialog=window.archive_dialog
items=[text.split(' — ')[0] for text in dialog.active_list.get(0,'end')]
dialog.active_list.selection_set(items.index(name)); dialog.archive_button.invoke()
assert name not in model.repo_names
items=[text.split(' — ')[0] for text in dialog.archived_list.get(0,'end')]
dialog.archived_list.selection_set(items.index(name)); dialog.restore_button.invoke()
assert name in model.repo_names
dialog.close(); root.destroy()
raw=path.read_bytes()
code = """from pathlib import Path
import sys
from vcs_lite.ui.main import build
path=Path(sys.argv[1]); raw=path.read_bytes()
root,model,pump=build(path);root.withdraw()
assert model.archive_available and sys.argv[2] in model.repo_names and path.read_bytes()==raw
root.destroy()
"""
restart=subprocess.run([sys.executable,'-c',code,str(path),name],capture_output=True,text=True)
assert restart.returncode==0,restart.stdout+restart.stderr
assert path.read_bytes()==raw
assert json.loads(path.read_text())['schema_version']==3
print(json.dumps({'composition_root':True,'archive_restore':True,'restart_without_write':True,'schema':3}))
