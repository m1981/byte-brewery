"""Start-up and Tk adapters that the rest of the suite replaces with fakes (REQ-VCS-210 gaps of 2026-11-12).

The OS is never touched: HOME, `defaults` and the clock are replaced; timers run on the hidden test root.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from vcs_lite.app.model import AppModel
from vcs_lite.core.settings import Settings
from vcs_lite.ui import keys, main
from vcs_lite.ui.keys import DoubleShift
from vcs_lite.ui.pump import TkPump, tk_later


def test_des_vcs_019_settings_default_to_application_support(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert main.parse_args([]).settings == tmp_path / "Library" / "Application Support" / "vcs-lite" / "settings.json"
    assert main.parse_args(["--settings", "inne/settings.json"]).settings == Path("inne/settings.json")


@pytest.mark.parametrize("answer, still", [("1\n", True), ("0\n", False), ("", False), (OSError("brak"), False),
                                           (subprocess.TimeoutExpired("defaults", 2), False)])
def test_des_vcs_042_reduce_motion_follows_the_macos_setting(monkeypatch, answer, still):
    """UI-REFERENCE §8 P4 (adopted by DES-VCS-042): with reduced motion the progress bar is full width, without
    animation. This reads the macOS setting; what the bar shows with it:
    `test_des_vcs_042_busy_bar_is_still_and_full_width_with_reduced_motion_and_slides_otherwise`."""
    def defaults(cmd, **_options):
        assert cmd == ["defaults", "read", "com.apple.universalaccess", "reduceMotion"]
        if isinstance(answer, Exception):
            raise answer
        return subprocess.CompletedProcess(cmd, 0, stdout=answer, stderr="")
    monkeypatch.setattr(main.subprocess, "run", defaults)
    assert main.reduce_motion() is still


def test_des_vcs_055_tk_later_schedules_and_cancels_on_the_root(tk_root):
    later, called = tk_later(tk_root), []
    later(0, lambda: called.append("a"))
    cancel = later(0, lambda: called.append("b"))
    cancel()
    tk_root.after(20)
    tk_root.update()
    assert called == ["a"]


class BusyWorker:
    def busy(self, key: str) -> bool:
        return key == "alpha"


def test_des_vcs_017_pump_reports_what_the_worker_is_busy_with(tk_root):
    pump = TkPump(tk_root, BusyWorker())
    assert (pump.busy("alpha"), pump.busy("beta")) == (True, False)


def test_des_vcs_057_double_shift_measures_time_in_monotonic_milliseconds(monkeypatch):
    monkeypatch.setattr(keys.time, "monotonic", lambda: 2.5)
    assert keys._now_ms() == 2500.0
    assert DoubleShift(lambda: None)._clock is keys._now_ms


@pytest.mark.parametrize("tool", ["_diff_tool", "_markdown_tool", "_markdown_reader", "_text_reader"])
def test_req_vcs_031_default_page_tools_read_the_theme_at_every_opening(tool, tmp_path):
    """White box on purpose: the default tools are built inside AppModel and only their command shows the theme."""
    model = AppModel(Settings(), git=None, worker=None, confirm=lambda title, message: False)
    page_tool = getattr(model._pages, tool)
    def theme_option() -> list[str]:
        argv = page_tool.command(tmp_path / "a.md", tmp_path / "b.md", "a", "b")
        return argv[argv.index("--theme"):][:2] if "--theme" in argv else []
    assert theme_option() == []
    model.markdown_theme = "dark"
    assert theme_option() == ["--theme", "dark"]
