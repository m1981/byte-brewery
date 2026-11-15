"""Event handlers called directly (REQ-VCS-210 gaps of 2026-11-12).

Tk delivers no pointer, wheel or focus events to the hidden test window, so each handler is called as its binding
would call it; the system clipboard is a fake.
"""

from __future__ import annotations

import tkinter as tk

import pytest

from test_history_panel import ManyCommits
from test_main_window import root, world  # noqa: F401 - shared fixtures
from test_search_dialog import shown, type_into  # noqa: F401 - shared fixtures
from vcs_lite.app.history import HistorySession
from vcs_lite.ui import theme
from vcs_lite.ui.history_panel import ROW
from vcs_lite.ui.main_window import PLACEHOLDER, MainWindow
from vcs_lite.ui.notes import NotesPanel, NoteStore
from vcs_lite.ui.widgets import Tooltip

C = theme.COLORS


# ---------- history: commit list (DES-VCS-070) ----------

@pytest.fixture
def commits(tk_root, world):  # noqa: F811
    """A mapped window with real geometry, as scrolling needs (like test_scrollbars)."""
    world.repo("alpha")
    world.start("alpha"); world.select("alpha")
    session = HistorySession(ManyCommits(700), world.worker, later=world.timers.later, model=world.model)
    world.worker.settle()
    top = tk.Toplevel(tk_root)
    top.geometry("1000x760")
    window = MainWindow(top, world.model, history=session)
    window.pack(fill=tk.BOTH, expand=True)
    top.update()
    yield window.history.commit_list, session
    top.destroy()


def test_des_vcs_070_arrow_down_moves_the_commit_selection(commits):
    commit_list, session = commits
    session.select(0)
    commit_list.press_down()
    assert session.selected == 1


def test_req_vcs_045_wheel_scrolls_a_long_commit_list(commits):
    commit_list, _ = commits
    top = commit_list.canvas.canvasy(0)
    commit_list.scroll(-3)
    commit_list.winfo_toplevel().update()
    assert commit_list.canvas.canvasy(0) > top


def commit_backgrounds(commit_list) -> dict[int, str]:
    """Commit row -> fill of the full-width row background drawn on the canvas (rows without one are left out)."""
    c = commit_list.canvas
    found = {}
    for item in c.find_withtag("all"):     # ids are new after every render, so they are read again each time
        if c.type(item) == "rectangle":
            x1, y1, _x2, y2 = c.coords(item)
            if x1 == 0 and y2 - y1 == ROW:
                found[int(y1) // ROW] = c.itemcget(item, "fill")
    return found


def test_des_vcs_070_hover_marks_one_commit_and_moves_with_the_pointer(commits):
    """UI-REFERENCE §12, commit row: selected `accent_soft`, under the pointer `row_hover`; one row at a time."""
    commit_list, session = commits
    canvas = commit_list.canvas
    assert {"<Motion>", "<Leave>"} <= set(canvas.bind())
    def move_to(index: int) -> None:                     # what the <Motion> binding does with the event's y
        commit_list._set_hover(commit_list.index_at(int(index * ROW + ROW / 2 - canvas.canvasy(0))))
    session.select(0)
    assert commit_backgrounds(commit_list) == {0: C["accent_soft"]}
    move_to(2)
    assert commit_backgrounds(commit_list) == {0: C["accent_soft"], 2: C["row_hover"]}
    move_to(3)
    assert commit_backgrounds(commit_list) == {0: C["accent_soft"], 3: C["row_hover"]}
    move_to(0)                                           # the selected row keeps its own colour
    assert commit_backgrounds(commit_list) == {0: C["accent_soft"]}
    move_to(3)
    commit_list._set_hover(-1)                           # what the <Leave> binding does
    assert commit_backgrounds(commit_list) == {0: C["accent_soft"]}


# ---------- search results (DES-VCS-057) ----------

@pytest.fixture
def results(shown, world):  # noqa: F811
    window, _, _ = shown
    dialog = window.open_search()
    type_into(dialog, world, "w")
    yield dialog.results
    dialog.close()


def test_des_vcs_057_a_click_selects_the_result_under_the_pointer(results):
    rows = results.rows()
    results.click(rows[1].top + 5)
    assert results.selected == 1
    results.click(rows[-1].top + 500)   # below the last row: nothing changes
    assert results.selected == 1


def test_des_vcs_057_phrase_field_has_an_accent_ring_only_while_focused(shown):  # noqa: F811
    """UI-REFERENCE §10, phrase field: outline 1 `control_border`, with focus 2 `accent`. The hidden test window gets
    no focus events of its own, so the handler is called as its <FocusIn>/<FocusOut> bindings call it."""
    window, _, _ = shown
    dialog = window.open_search()
    assert dialog.phrase_entry.bind("<FocusIn>") and dialog.phrase_entry.bind("<FocusOut>")
    def outline() -> tuple[str, str]:                    # the ring around the field, then the field's own border
        return dialog._ring.cget("bg"), dialog._field.cget("highlightbackground")
    dialog._focus_ring(False)
    assert outline() == (C["panel"], C["control_border"])
    dialog._focus_ring(True)
    assert outline() == (C["accent"], C["accent"])
    dialog._focus_ring(False)
    assert outline() == (C["panel"], C["control_border"])
    dialog.close()


def result_backgrounds(results) -> list[str]:
    """Fill of each result row's background, in row order, as drawn on the canvas."""
    c = results.canvas
    fills = {int(c.coords(item)[1]): c.itemcget(item, "fill")
             for item in c.find_withtag("row") if c.type(item) == "rectangle"}
    return [fills[row.top] for row in results.rows()]


def test_des_vcs_057_hover_follows_the_pointer_and_leaves(results):
    """UI-REFERENCE §10, result row: selected `accent_soft`, under the pointer `row_hover`; one row at a time."""
    assert {"<Motion>", "<Leave>"} <= set(results.canvas.bind())
    rows = results.rows()
    assert len(rows) >= 3 and results.selected == 0
    plain = [C["accent_soft"]] + [C["bg"]] * (len(rows) - 1)
    assert result_backgrounds(results) == plain
    results.hover(rows[1].top + 5)                       # what <Motion> does with the event's y
    assert result_backgrounds(results) == [C["accent_soft"], C["row_hover"]] + [C["bg"]] * (len(rows) - 2)
    results.hover(rows[2].top + 5)
    assert result_backgrounds(results) == [C["accent_soft"], C["bg"], C["row_hover"]] + [C["bg"]] * (len(rows) - 3)
    results.hover(rows[0].top + 5)                       # the selected row keeps its own colour
    assert result_backgrounds(results) == plain
    results.hover(rows[2].top + 5)
    results.hover(-1)                                    # what <Leave> does
    assert result_backgrounds(results) == plain


def test_req_vcs_045_wheel_scrolls_only_a_result_list_taller_than_its_window(results, monkeypatch):
    """The dialog lives in the hidden window, so its height is set here and the scroll command is recorded."""
    scrolled = []
    monkeypatch.setattr(results.canvas, "yview_scroll", lambda number, what: scrolled.append((number, what)))
    monkeypatch.setattr(results.canvas, "winfo_height", lambda: 10_000)
    results.scroll(-3)                                   # every row fits: nothing to scroll
    assert scrolled == []
    monkeypatch.setattr(results.canvas, "winfo_height", lambda: 10)
    results.scroll(-3)
    assert scrolled == [(3, "units")]


# ---------- main window: notes and the message field (REQ-VCS-046, DES-VCS-042) ----------

def test_req_vcs_046_notes_column_hides_and_comes_back(root, world, tmp_path):  # noqa: F811
    world.repo("alpha")
    window = MainWindow(root, world.start("alpha"), notes_store=NoteStore(tmp_path / "notes"))
    window.pack()
    world.select("alpha")
    assert str(window.notes) in map(str, window.notes_split.panes())
    window.toggle_notes()
    assert str(window.notes) not in map(str, window.notes_split.panes())
    window.toggle_notes()
    assert str(window.notes) in map(str, window.notes_split.panes())


def test_des_vcs_042_leaving_an_empty_message_field_brings_the_placeholder_back(root, world):  # noqa: F811
    world.repo("alpha")
    window = MainWindow(root, world.start("alpha"))
    world.select("alpha")
    window.type_message("wip")
    window.message_box.delete("1.0", tk.END)
    window._message_focus_out()
    assert window.message_box.get("1.0", "end-1c") == PLACEHOLDER
    window.type_message("wip")
    window._message_focus_out()                          # a typed message stays
    assert window.message_box.get("1.0", "end-1c") == "wip"


def test_req_vcs_046_copy_takes_the_selection_or_the_whole_note(tk_root, tmp_path):
    copied = []
    panel = NotesPanel(tk_root, NoteStore(tmp_path / "notes"), clipboard=copied.append, on_hide=lambda: None)
    panel.select_repo(tmp_path / "a")
    panel.editor.insert("1.0", "prompt dla agenta")
    panel.copy_text()
    panel.editor.tag_add("sel", "1.7", "1.10")
    panel.copy_text()
    assert copied == ["prompt dla agenta", "dla"]
    panel.destroy()


# ---------- tooltips (DES-VCS-042) ----------

@pytest.fixture
def anchor(tk_root):
    label = tk.Label(tk_root, text="cel")
    label.pack()
    yield label
    label.destroy()


def test_des_vcs_090_tooltip_waits_then_shows_its_text(anchor):
    tip = Tooltip(anchor, lambda: "Podpowiedź", follow_pointer=True)
    tip._schedule()
    assert tip._after is not None and tip._tip is None
    tip._show()
    labels = [w for w in tip._tip.winfo_children() if isinstance(w, tk.Label)]
    assert [w.cget("text") for w in labels] == ["Podpowiedź"]
    tip.hide()
    assert tip._tip is None and tip._after is None


def test_des_vcs_090_tooltip_moving_pointer_hides_and_waits_again(anchor):
    tip = Tooltip(anchor, lambda: "Podpowiedź", follow_pointer=True)
    tip._show()
    tip._move()
    assert tip._tip is None and tip._after is not None
    tip.hide()


def test_des_vcs_090_tooltip_without_text_shows_nothing(anchor):
    tip = Tooltip(anchor, lambda: None)
    tip._show()
    assert tip._tip is None
