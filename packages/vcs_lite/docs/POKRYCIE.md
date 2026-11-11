# Rejestr rozstrzygnięć pokrycia (REQ-VCS-210)

Funkcje `src/vcs_lite/`, których pełna suita nie wykonuje, a które zostają w kodzie z uzasadnieniem. Rozstrzyganie według [T-VCS-02](DESIGN.md#t-vcs-02--rozstrzygnięcie-funkcji-w-analizie-luk); przebieg i raport: `tools/coverage_review.py` (DES-VCS-087). Pojęcia: [primer, rozdział 3.2](PRIMER-WERYFIKACJA.md#32-rozstrzyganie-luk-do-178c-punkt-6443).

- **Symbol:** ścieżka modułu względem `src/` i kwalifikowana nazwa, np. `vcs_lite/ui/main.py:main`.
- **Kategoria:** tylko trwałe — ANALIZA (brak testu automatycznego, zachowanie sprawdzone inaczej) albo DEZAKTYWOWANY (celowo nieużywane w tej konfiguracji). Brak testu, brak w wymaganiach i kod martwy rozstrzyga się w przyroście, nie tutaj.
- **Dowód:** krok [MANUAL-UI](MANUAL-UI.md), DES albo DEC, który pokazuje, jak zachowanie jest sprawdzane.
- Wpis dla funkcji wykonanej, abstrakcyjnej albo usuniętej jest zgłaszany jako nieaktualny; usuń go.

| Symbol | Kategoria | Uzasadnienie | Dowód |
|---|---|---|---|
| `vcs_lite/ui/main.py:main` | ANALIZA | Punkt wejścia `vcs-lite`: buduje okno i oddaje sterowanie pętli Tk do zamknięcia; testy nie uruchamiają pętli głównej. | MANUAL-UI krok 1; VER-VCS-013 |
| `vcs_lite/ui/main.py:build` | ANALIZA | Całe okno z prawdziwym gitem i ustawieniami; wykonywane w osobnym procesie pomiaru, którego pokrycia się nie mierzy (DEC-VCS-140). | DES-VCS-034; `test_at_vcs_016_vcs_lite_stays_within_85_mib_with_an_open_compare` |
| `vcs_lite/ui/main.py:build.close` | ANALIZA | Zamknięcie okna z ochroną niezapisanej notatki; sprawdzane w osobnym procesie aplikacji. | `test_req_vcs_046_close_failure_keeps_text_and_retry_saves` |
| `vcs_lite/ui/main.py:ask` | ANALIZA | Modalne pytanie `messagebox` blokowałoby test; kiedy i o co aplikacja pyta, sprawdzają testy z atrapą `confirm`. | `test_req_vcs_013_branch_without_upstream_asks_before_pushing`, `test_req_vcs_009_the_window_shows_the_emptied_message_before_the_upstream_question` |
| `vcs_lite/ui/main.py:_bring_to_front` | ANALIZA | Wysunięcie okna nad terminal przy starcie; widać je tylko na prawdziwym ekranie. | MANUAL-UI krok 1 |
| `vcs_lite/core/pageview.py:open_with_macos` | ANALIZA | Uruchamia `open` macOS; testy nigdy nie otwierają prawdziwych aplikacji i dostają atrapę `opened`. | MANUAL-UI krok 17; `test_req_vcs_034_open_in_app_from_the_menu` |
| `vcs_lite/ui/main_window.py:MainWindow._to_clipboard` | ANALIZA | Prawdziwy schowek systemu; testy dostają atrapę `clipboard`, żeby nie ruszać schowka użytkownika. | MANUAL-UI krok 19 |
| `vcs_lite/ui/file_list.py:FileList.open_menu` | ANALIZA | `tk_popup` blokuje test na macOS; pozycje i polecenia menu liczy testowane `prepare_menu`. | MANUAL-UI krok 17; `test_des_vcs_024_right_click_and_two_finger_click_open_the_menu` |
| `vcs_lite/ui/history_panel.py:CommitList.open_menu` | ANALIZA | `tk_popup` blokuje test na macOS; pozycje menu commita liczy testowane `prepare_menu`. | MANUAL-UI krok 22; `test_at_vcs_060_details_files_open_the_diff_and_the_menu_copies_the_address` |
