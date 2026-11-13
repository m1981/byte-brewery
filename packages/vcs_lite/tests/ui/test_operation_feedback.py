"""Error banner (P3) and operation in progress (P4) in the window."""

from __future__ import annotations

import tkinter as tk

import pytest
from test_main_window import conflicted, root, world  # noqa: F401 - shared fixtures

from vcs_lite.core.status import Group
from vcs_lite.ui import theme
from vcs_lite.ui.main_window import MainWindow

C, S = theme.COLORS, theme.SPACE


def test_des_vcs_043_banner_shows_the_failed_operation_and_closes(root, world):  # noqa: F811
    conflicted(world, "gamma")
    model = world.start("gamma")
    window = MainWindow(root, model)
    world.select("gamma")
    assert not window.banner.winfo_ismapped() and window.banner.winfo_manager() == ""
    model.toggle(next(c for c in model.files(Group.CONFLICTS))); world.worker.settle()
    assert window.banner.winfo_manager() == "pack"
    assert window.banner_title.cget("text") == "Oznaczenie jako rozwiązany nie powiodło się"
    assert "linia 1" in window.banner_body.get("1.0", "end-1c")
    window.close_banner()
    assert window.banner.winfo_manager() == "" and model.error is None


def test_des_vcs_042_banner_has_8_pt_corners_a_red_left_edge_and_the_reference_padding(root, world):  # noqa: F811
    conflicted(world, "gamma")
    model = world.start("gamma")
    window = MainWindow(root, model)
    window.pack(fill="both", expand=True)
    world.select("gamma")
    model.toggle(next(c for c in model.files(Group.CONFLICTS))); world.worker.settle()
    root.update_idletasks()
    c = window.banner
    assert c.winfo_class() == "Canvas"
    background = c.find_withtag("banner_bg")
    assert {c.itemcget(i, "fill") for i in background} == {"#fbe3e1"}
    corners = [c.coords(i) for i in background if c.type(i) == "oval"]
    assert corners and all(x2 - x1 == 16 for x1, _, x2, _ in corners)  # radius 8
    edge = c.find_withtag("banner_edge")
    assert edge and {c.itemcget(i, "fill") for i in edge} == {"#c2302a"}
    assert min(c.coords(i)[0] for i in edge) == 0
    [content] = c.find_withtag("banner_content")
    assert c.coords(content) == [15.0, 8.0]  # 3 edge + 12 left, 8 top (UI-REFERENCE §8 P3)
    assert int(c.cget("height")) == c.nametowidget(c.itemcget(content, "window")).winfo_reqheight() + 16


def test_des_vcs_043_busy_bar_runs_only_during_an_operation(root, world):  # noqa: F811
    r = world.repo("alpha")
    r.write("a.py", "a\n"); r.git("add", "a.py")
    model = world.start("alpha")
    window = MainWindow(root, model)
    world.select("alpha")
    model.message = "fix"
    model.commit()
    assert window.busy_text.cget("text") == "Zapisywanie commita…"
    assert window.busy_bar.winfo_manager() == "place" and window.busy_animating
    world.worker.settle()
    assert window.busy_text.cget("text") == ""
    assert window.busy_bar.winfo_manager() == "" and not window.busy_animating  # no timer while idle (REQ-VCS-101)


def test_des_vcs_043_reduced_motion_shows_a_still_bar_and_stops_cleanly(root, world):  # noqa: F811
    r = world.repo("alpha")
    r.write("a.py", "a\n"); r.git("add", "a.py")
    model = world.start("alpha")
    window = MainWindow(root, model, reduce_motion=True)
    world.select("alpha")
    model.message = "fix"
    model.commit()
    assert window.busy_bar.winfo_manager() == "place" and window._busy_after is None  # no animation timer
    world.worker.settle()
    assert window.busy_bar.winfo_manager() == "" and not window.busy_animating


def busy_segments(window) -> list[list[float]]:
    """Coordinates of the accent rectangles drawn on the progress bar."""
    c = window.busy_bar
    return [c.coords(item) for item in c.find_withtag("all")
            if c.type(item) == "rectangle" and c.itemcget(item, "fill") == C["accent"]]


@pytest.mark.parametrize("reduce_motion", [True, False])
def test_des_vcs_042_busy_bar_is_still_and_full_width_with_reduced_motion_and_slides_otherwise(
        tk_root, world, reduce_motion):  # noqa: F811
    """UI-REFERENCE §8 P4: a 2 pt bar under the toolbar; a 30 % `accent` segment sliding left to right while an
    operation runs; with reduced motion the full width, without animation. Reading the macOS setting:
    `test_des_vcs_042_reduce_motion_follows_the_macos_setting`; no timer while idle and after the operation:
    `test_des_vcs_043_busy_bar_runs_only_during_an_operation`, `test_des_vcs_043_reduced_motion_shows_a_still_bar_and_stops_cleanly`.

    A mapped window, because the bar takes its width from the layout. The bar is measured at the second operation:
    at the first one it is drawn before it has a width (product fault reported in step F3.1 of the repair plan)."""
    r = world.repo("alpha")
    model = world.start("alpha")
    top = tk.Toplevel(tk_root)
    top.geometry("1000x700")
    window = MainWindow(top, model, reduce_motion=reduce_motion)
    window.pack(fill=tk.BOTH, expand=True)
    world.select("alpha")
    top.update()
    for name in ("a.py", "b.py"):                       # the first commit only gives the bar its width
        world.worker.settle()
        r.write(name, "x\n"); r.git("add", name)
        model.refresh_all(); world.worker.settle()
        model.message = f"add {name}"
        model.commit()
        assert window.busy_text.cget("text") == "Zapisywanie commita…"
        top.update()
    width = window.busy_bar.winfo_width()
    assert width > 100
    [before] = busy_segments(window)
    top.after(50)
    top.update()                                         # a frame of the animation is due by now
    [after] = busy_segments(window)
    height = S["busy_bar_height"]
    if reduce_motion:
        assert before == after == [0, 0, width, height]
    else:
        assert before[2] - before[0] == pytest.approx(width * S["busy_bar_share"])
        assert after[2] - after[0] == pytest.approx(width * S["busy_bar_share"])
        assert after[0] != before[0] and (before[1], before[3]) == (0, height)
    world.worker.settle()
    top.destroy()
