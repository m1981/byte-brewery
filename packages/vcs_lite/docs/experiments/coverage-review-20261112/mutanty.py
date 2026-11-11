"""Hand mutation check: each mutant must make its test fail; the file is always restored."""
import subprocess, sys
from pathlib import Path
root = Path(sys.argv[1]); py = sys.argv[2]
SRC = root / "src" / "vcs_lite"
MUTANTS = [
    ("ui/main.py", 'return out.stdout.strip() == "1"', 'return out.stdout.strip() == "0"', "tests/ui/test_startup_adapters.py", "reduce_motion"),
    ("ui/main.py", 'default=default_settings_path(),', 'default=Path("settings.json"),', "tests/ui/test_startup_adapters.py", "settings_default"),
    ("ui/pump.py", "return lambda: widget.after_cancel(ident)", "return lambda: None", "tests/ui/test_startup_adapters.py", "tk_later"),
    ("ui/pump.py", "return self._worker.busy(key)", "return False", "tests/ui/test_startup_adapters.py", "pump_reports"),
    ("ui/keys.py", "return time.monotonic() * 1000", "return time.monotonic()", "tests/ui/test_startup_adapters.py", "monotonic_milliseconds"),
    ("app/model.py", "        return self._settings.markdown_theme\n\n    @property\n    def has_external_tool", '        return "system"\n\n    @property\n    def has_external_tool', "tests/ui/test_startup_adapters.py", "theme_at_every"),
    ("ui/history_panel.py", "            self.session.move(+1)", "            self.session.move(0)", "tests/ui/test_direct_handlers.py", "arrow_down"),
    ("ui/history_panel.py", '            c.yview_scroll(-delta, "units")', '            pass', "tests/ui/test_direct_handlers.py", "wheel_scrolls_a_long"),
    ("ui/search_dialog.py", "            self._session.select(index)\n\n    def double_click", "            pass\n\n    def double_click", "tests/ui/test_direct_handlers.py", "click_selects"),
    ("ui/search_dialog.py", "        if self._content_height() > self.canvas.winfo_height():", "        if True:", "tests/ui/test_direct_handlers.py", "taller_than"),
    ("ui/main_window.py", "            self.notes_split.forget(self.notes)", "            pass", "tests/ui/test_direct_handlers.py", "hides_and_comes_back"),
    ("ui/main_window.py", "        if not self._message_text():\n            self._show_placeholder()", "        if False:\n            self._show_placeholder()", "tests/ui/test_direct_handlers.py", "placeholder_back"),
    ("ui/notes.py", "        if self.editor.tag_ranges('sel'):", "        if False:", "tests/ui/test_direct_handlers.py", "selection_or_the_whole"),
    ("ui/widgets.py", "        if not text:\n            return\n        self._tip = tk.Toplevel", "        if text:\n            return\n        self._tip = tk.Toplevel", "tests/ui/test_direct_handlers.py", "tooltip"),
]
killed = 0
for rel, old, new, test, key in MUTANTS:
    path = SRC / rel; original = path.read_text()
    assert original.count(old) == 1, (rel, old)
    try:
        path.write_text(original.replace(old, new))
        rc = subprocess.run([py, "-m", "pytest", "-p", "no:cacheprovider", "-q", test, "-k", key], cwd=root, capture_output=True).returncode
    finally:
        path.write_text(original)
    killed += rc != 0
    print(f"{'zabity ' if rc else 'PRZEŻYŁ'}  {rel}: {key}")
print(f"zabite {killed} z {len(MUTANTS)}")
