# Raport pokrycia — REQ-VCS-210

- Wersja: d239cc9 (kopia indeksu)
- Zakres: pełna suita pytest; pokrycie gałęzi tylko w procesie pytest, bez procesów potomnych (DEC-VCS-140)
- Czas przebiegu: 90.1 s
- Blokady: 29

## Błędy rejestru (blokują)

- brak

## Luki bez rozstrzygnięcia (blokują)

- vcs_lite/app/model.py:AppModel._page_theme: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/core/pageview.py:open_with_macos: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/core/settings.py:default_settings_path: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/file_list.py:FileList.open_menu: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/history_panel.py:CommitList._set_hover: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/history_panel.py:CommitList.open_menu: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/history_panel.py:CommitList.press_down: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/history_panel.py:CommitList.scroll: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/keys.py:_now_ms: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:_bring_to_front: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:ask: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:build.close: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:build: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:main: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:parse_args: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main.py:reduce_motion: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main_window.py:MainWindow._message_focus_out: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main_window.py:MainWindow._to_clipboard: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/main_window.py:MainWindow.toggle_notes: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/notes.py:NotesPanel.copy_text: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/pump.py:TkPump.busy: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/pump.py:tk_later.later: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/pump.py:tk_later: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/search_dialog.py:ResultList.click: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/search_dialog.py:ResultList.hover: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/search_dialog.py:ResultList.scroll: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/widgets.py:Tooltip._move: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/widgets.py:Tooltip._schedule: REQ-VCS-210: luka bez rozstrzygnięcia
- vcs_lite/ui/widgets.py:Tooltip._show: REQ-VCS-210: luka bez rozstrzygnięcia

## Kandydaci na kod martwy (blokują)

- brak

## Luki zarejestrowane

- brak

## Wpisy nieaktualne

- brak

## Moduły

| Moduł | Instrukcje | Niewykonane linie | Gałęzie częściowe |
|---|---|---|---|
| vcs_lite/__init__.py | 0 | 0 | 0 |
| vcs_lite/app/__init__.py | 0 | 0 | 0 |
| vcs_lite/app/history.py | 202 | 9 | 12 |
| vcs_lite/app/model.py | 461 | 9 | 12 |
| vcs_lite/app/opening.py | 100 | 6 | 4 |
| vcs_lite/app/search.py | 129 | 4 | 6 |
| vcs_lite/app/worker.py | 50 | 0 | 0 |
| vcs_lite/core/__init__.py | 0 | 0 | 0 |
| vcs_lite/core/browser.py | 22 | 3 | 1 |
| vcs_lite/core/changes.py | 54 | 1 | 1 |
| vcs_lite/core/difftool.py | 58 | 0 | 0 |
| vcs_lite/core/filekind.py | 24 | 2 | 0 |
| vcs_lite/core/gitcli.py | 115 | 2 | 0 |
| vcs_lite/core/gitdetails.py | 86 | 5 | 3 |
| vcs_lite/core/gitgrep.py | 42 | 0 | 0 |
| vcs_lite/core/gitlog.py | 113 | 3 | 2 |
| vcs_lite/core/graph.py | 83 | 1 | 1 |
| vcs_lite/core/log.py | 101 | 0 | 0 |
| vcs_lite/core/mddiff.py | 157 | 1 | 4 |
| vcs_lite/core/mdpage.py | 139 | 2 | 2 |
| vcs_lite/core/pagekit.py | 60 | 1 | 1 |
| vcs_lite/core/pageview.py | 40 | 3 | 0 |
| vcs_lite/core/repo.py | 136 | 3 | 3 |
| vcs_lite/core/search.py | 66 | 0 | 1 |
| vcs_lite/core/settings.py | 93 | 4 | 0 |
| vcs_lite/core/status.py | 99 | 0 | 2 |
| vcs_lite/core/textpage.py | 132 | 1 | 2 |
| vcs_lite/ui/__init__.py | 0 | 0 | 0 |
| vcs_lite/ui/file_list.py | 729 | 23 | 22 |
| vcs_lite/ui/history_panel.py | 478 | 39 | 19 |
| vcs_lite/ui/keys.py | 31 | 1 | 1 |
| vcs_lite/ui/main.py | 75 | 40 | 1 |
| vcs_lite/ui/main_window.py | 459 | 17 | 8 |
| vcs_lite/ui/notes.py | 127 | 9 | 6 |
| vcs_lite/ui/pump.py | 33 | 6 | 2 |
| vcs_lite/ui/scrolling.py | 22 | 0 | 0 |
| vcs_lite/ui/search_dialog.py | 333 | 15 | 5 |
| vcs_lite/ui/settings_dialog.py | 119 | 5 | 1 |
| vcs_lite/ui/sidebar.py | 150 | 2 | 3 |
| vcs_lite/ui/theme.py | 25 | 0 | 0 |
| vcs_lite/ui/tkenv.py | 10 | 0 | 0 |
| vcs_lite/ui/widgets.py | 218 | 29 | 7 |
