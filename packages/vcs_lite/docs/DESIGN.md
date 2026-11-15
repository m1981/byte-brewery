# vcs-lite — projekt techniczny v1

Projekt realizuje [SPEC.md](SPEC.md) na stosie z DEC-VCS-012. Każda decyzja projektowa (DES) wskazuje wymagania, które obsługuje. Projekt zaakceptowany 2026-10-21 (DEC-VCS-030) z poprawkami DEC-VCS-024–029. Pytania projektowe są we wspólnym rejestrze w SPEC.md.

## Ograniczenia wejściowe

| Ograniczenie | Źródło |
|---|---|
| Python + Tkinter/ttk, git przez CLI, bez zewnętrznych zależności w czasie działania. | DEC-VCS-012 |
| Footprint ≤ 85 MiB w warunkach REQ-VCS-100; brak pracy w tle w bezczynności. | REQ-VCS-100–101, DEC-VCS-013 |
| Pakiet w workspace uv byte-brewery: `packages/vcs_lite/`, układ `src/` + `tests/`, budowanie hatchling, jak `packages/utils`. | DEC-VCS-005, konwencja repo |
| Uruchamianie w środowisku workspace: `requires-python = ">=3.10"`, obecnie Python 3.12.11 z Tk 8.6. | `pyproject.toml`, `.venv`, sprawdzone 2026-10-21; DEC-VCS-025 |

## Architektura

Trzy warstwy. Tk występuje tylko w najwyższej, więc całą logikę i większość scenariuszy AT da się testować bez ekranu.

```
ui/ (Tk)          okno, widoki; tylko rysuje stan i przekazuje zdarzenia
   ▲  stan             │ zdarzenia
   │                   ▼
app/ (bez Tk)     AppModel: stan aplikacji, reguły aktywności przycisków,
                  szkice wiadomości, S-VCS-01; zleca operacje do Worker
   ▲  wyniki           │ operacje
   │                   ▼
core/ (bez Tk)    gitcli · status · repo · difftool · settings
```

| Moduł | Odpowiedzialność | REQ |
|---|---|---|
| `core/gitcli.py` | Jedyne miejsce, które uruchamia `git`: środowisko, limity czasu, dekodowanie wyjścia, zamiana błędów na wynik. | REQ-VCS-010, REQ-VCS-014, REQ-VCS-017 |
| `core/status.py` | Czysta funkcja: bajty `git status --porcelain=v2 -z --branch` → `RepoStatus` (gałąź, upstream, ahead/behind, wpisy). Implementuje T-VCS-01. | REQ-VCS-003–004, REQ-VCS-019 |
| `core/repo.py` | Operacje na jednym repo: status, treść stron diffu, stage, unstage, commit, push, pull. | REQ-VCS-005, REQ-VCS-009–013, REQ-VCS-020 |
| `core/difftool.py` | Port `ExternalDiffTool` i adapter `CommandTemplateDiffTool` (DES-VCS-036–039). Zastępuje wbudowany `diffmodel` (DEC-VCS-035). | REQ-VCS-023 |
| `core/settings.py` | Skan `rootdir` i trwały zapis wyboru repo. | REQ-VCS-001, DEC-VCS-007, DEC-VCS-016 |
| `app/model.py` | `AppModel`: lista repo, wybrane repo, grupy plików, aktywność przycisków, szkice per repo, stan S-VCS-01. | REQ-VCS-002, REQ-VCS-009, REQ-VCS-016, REQ-VCS-021–022 |
| `app/worker.py` | Wykonanie operacji poza wątkiem Tk; najwyżej jedna operacja na repo naraz. | REQ-VCS-016, REQ-VCS-101 |
| `core/search.py` | Wartości wyszukiwania bez I/O: zapytanie, maska, trafienie, wynik, `match_spans`, `clip_line`; port `TextSearcher`. | REQ-VCS-033 |
| `core/gitgrep.py` | Adapter `GitGrepSearcher` portu `TextSearcher` na `git grep`. | REQ-VCS-033 |
| `app/search.py` | `SearchSession`: stan okna wyszukiwania bez Tk, opóźnienie, numer zapytania, przerywanie, otwieranie trafień. | REQ-VCS-033 |
| `core/pagekit.py`, `core/textpage.py`, `core/pageview.py`, `core/filekind.py`, `core/browser.py` | Strony w przeglądarce (wspólne części, diff lewo–prawo, adaptery), typ pliku, domyślna przeglądarka. | REQ-VCS-023, REQ-VCS-034 |
| `core/log.py`, `core/gitlog.py`, `core/graph.py` | Historia: wartości i port, adapter na `git log`, układ grafu gałęzi. | REQ-VCS-037, REQ-VCS-038 |
| `app/history.py`, `app/opening.py` | `HistorySession`: stan panelu historii bez Tk; `PageOpener`: otwieranie stron według typu pliku. | REQ-VCS-037, REQ-VCS-040 |
| `ui/*.py` | `MainWindow` (E-01), `RepoList`, `FileTree`, `DiffView`, `CommitBar`, `SettingsDialog` (E-02), `SearchDialog` (E-04), `DoubleShift` (`ui/keys.py`), `HistoryPanel` (E-06). | E-01, E-02, E-04, E-06 |

## Decyzje projektowe

### Wywoływanie gita

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-001 | Każde wywołanie: `git -C <repo> -c core.quotepath=false …`, `stdin=DEVNULL` (poza commitem), wyjście jako bajty. Komunikaty dla użytkownika dekodowane UTF-8 z `errors="replace"`. | REQ-VCS-008, REQ-VCS-010 |
| DES-VCS-002 | Środowisko: `GIT_TERMINAL_PROMPT=0`, żeby git nie pytał o hasło w niewidocznym terminalu. `GIT_OPTIONAL_LOCKS=0` przy odczytach, żeby `git status` nie przepisywał indeksu. | REQ-VCS-014, REQ-VCS-017; AT-VCS-017 |
| DES-VCS-003 | Limity czasu: operacje lokalne 30 s, push i pull 120 s. Przekroczenie kończy proces i daje komunikat zamiast zawieszenia. | REQ-VCS-014, AT-VCS-015 |
| DES-VCS-004 | SSH: jeśli użytkownik nie ustawił `GIT_SSH_COMMAND` ani `core.sshCommand`, narzędzie dodaje `ssh -o BatchMode=yes`, żeby ssh nie czekał na hasło do klucza. Ustawień użytkownika nie nadpisuje. | REQ-VCS-014, DEC-VCS-026 |

### Status i grupy

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-005 | Polecenie statusu: `git status --porcelain=v2 -z --branch --untracked-files=all`. Ignorowane pliki nie są zgłaszane, bo nie ma `--ignored`. | REQ-VCS-003–004, DEC-VCS-006 |
| DES-VCS-006 | Parser rozpoznaje nagłówki `# branch.oid`, `# branch.head`, `# branch.upstream`, `# branch.ab` oraz wpisy `1`, `2`, `u`, `?`. Wpis trafia do grup zgodnie z T-VCS-01 (REQ-VCS-003, REQ-VCS-019). Brak HEAD rozpoznawany po `# branch.oid (initial)`, detached HEAD po `# branch.head (detached)`. | T-VCS-01, UC-VCS-02 2b |

### Treść stron diffu

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-007 | HEAD: `git cat-file blob HEAD:<ścieżka>`. Indeks: `git cat-file blob :<ścieżka>`. Kopia robocza: odczyt pliku z dysku. Strona „pusta” to pusty tekst. Treść trafia do zewnętrznego narzędzia (DES-VCS-038). | T-VCS-01, REQ-VCS-023 |
| DES-VCS-008 | Strona diffu (DES-VCS-059) sprawdza obie strony przed porównaniem: plik jest binarny, jeśli pierwsze 8000 bajtów zawiera bajt NUL (ta sama heurystyka co w gicie), a za duży powyżej 2 MB; wtedy pokazuje komunikat z rozmiarami zamiast diffu. Tekst dekodowany UTF-8 z `errors="replace"`. Obowiązuje od DEC-VCS-105 (wcześniej uśpione). | REQ-VCS-007, REQ-VCS-008, REQ-VCS-100 |
| DES-VCS-009 | WYCOFANE (DEC-VCS-035): wbudowany `diffmodel` na `difflib` zastąpiony zewnętrznym narzędziem. | REQ-VCS-006 |
| DES-VCS-010 | WYCOFANE (DEC-VCS-035): liczenie wbudowanego diffu w wątku Worker. | REQ-VCS-006 |

### Operacje zmieniające repo

| ID | Polecenie | REQ |
|---|---|---|
| DES-VCS-011 | Stage: `git add -- <ścieżka>`; obejmuje też usunięcia. | REQ-VCS-005 |
| DES-VCS-044 | Oznaczenie konfliktu jako rozwiązanego: `GitRepo.mark_resolved(change)`. Gdy plik istnieje, czyta go jako bajty i szuka pierwszej linii zaczynającej się od `<<<<<<<`, `>>>>>>>` albo `|||||||` (znaczniki domyślnej długości 7). Znaleziona linia: wyjątek `UnresolvedConflict` z nazwą pliku i numerem linii, bez wywołania gita. Brak znaczników: `git add -- <plik>`. Brak pliku w kopii roboczej (konflikt zmieniony/usunięty rozwiązany usunięciem): `git rm -q -- <plik>`. Sama linia `=======` nie jest sprawdzana, bo w Markdownie podkreśla nagłówek; rozwiązany plik i tak nie ma `<<<<<<<` ani `>>>>>>>`. Ograniczenie: inna długość znaczników ustawiona atrybutem `conflict-marker-size` nie jest wykrywana. W `AppModel` spacja na wierszu z grupy Conflicts wywołuje `mark_resolved`. | REQ-VCS-024, DEC-VCS-050 |
| DES-VCS-046 | Trwający merge: `GitRepo.status()` ustala katalog gita bez wywołania gita: `.git` jako katalog albo plik `gitdir: <ścieżka>` (worktree, `--separate-git-dir`), i sprawdza w nim istnienie `MERGE_HEAD` (decyzja agenta: `GitRepo` powstaje przy każdej operacji, więc zapamiętanie wyniku `git rev-parse` nie miałoby gdzie żyć). Wynik w `RepoStatus.merging`. `AppModel`: przy `merging` i braku Conflicts Commit nie wymaga Staged (REQ-VCS-027); `git commit -F -` (DES-VCS-013) tworzy commit scalający. Stan repo SCALANIE zamiast CZYSTE (S-VCS-01). Druga linia w pasku bocznym z dopiskiem „· merge” przy każdym trwającym merge. Wygląd według P11 (UI-REFERENCE.md §8). | REQ-VCS-027, DEC-VCS-065, DEC-VCS-068, DEC-VCS-069 |
| DES-VCS-048 | Dopisanie do `.gitignore`: `GitRepo.ignore(files, folders)`, gdzie `folders` mapuje folder na jego pliki nieśledzone. Folder bez plików śledzonych (`git ls-files -- <folder>/` puste) daje `/<folder>/`, który obejmuje też jego podfoldery, inaczej wzorce jego plików nieśledzonych; plik w folderze zapisanym w całości jest pomijany. Każdy wzorzec zaczyna się od `/`, więc `#` i `!` nie są na początku linii i nie wymagają „\”; „\” dostają `*`, `?`, `[`, `]`, `\\` i spacje na końcu. Plik czytany jako bajty: linie już obecne nie są dopisywane, brak nowej linii na końcu jest uzupełniany, CRLF zostaje CRLF. Zapis przez dopisanie (`open("ab")`); błąd otwarcia (np. plik tylko do odczytu) zostawia plik bez zmian i trafia do paska błędu („Dodanie do .gitignore nie powiodło się”). Operacja przez Worker jak stage. W menu N to liczba wpisów po scaleniu folderu z jego plikami, liczona bez gita (decyzja agenta: folder z plikami śledzonymi może dać więcej linii). | REQ-VCS-030, REQ-VCS-017, DEC-VCS-074 |
| DES-VCS-049 | Wyrenderowany diff Markdown w trzech modułach bez Tk: `core/mddiff.py` (bloki, dopasowanie, słowa), `core/mdpage.py` (strona HTML i wejście osobnego procesu `python -m vcs_lite.core.mdpage <lewa> <prawa> <tytuł lewej> <tytuł prawej> [--base DIR] [--no-open]`) oraz `core/mdview.py` (adapter `MarkdownDiffTool` na porcie `ExternalDiffTool`, więc strony i pliki tymczasowe obsługuje `difftool.compare`; `--base` tylko dla strony z kopii roboczej). Okno nie importuje `markdown_it`. Surowy HTML wyłączony (`html: False`); jedyny wyjątek to reguła parsera dla `<br>` bez atrybutów (DEC-VCS-088). Motyw: `--theme light|dark` ustawia `data-theme` na stronie, `system` zostawia `prefers-color-scheme`; wartość z `Settings.markdown_theme`, czytana przy każdym otwarciu; przełącznik w menu Widok (DEC-VCS-083). Czcionka treści: Open Sans 400, 600 i kursywa 400 z Google Fonts, pogrubienia w wadze 600, `font-synthesis: none` (DEC-VCS-086); zmienione słowa podkreśleniem: `ins` ciągłe w `--add`, `del` kropkowane w `--del` z tekstem `--dim` (DEC-VCS-087), dopuszczona w CSP tylko dla `fonts.googleapis.com` (styl) i `fonts.gstatic.com` (pliki) (DEC-VCS-084). `markdown-it-py` dzieli każdą stronę na bloki z numerami linii (`map`): nagłówek, akapit, element listy, wiersz tabeli, blok kodu. `difflib.SequenceMatcher` dopasowuje listy bloków, a w zmienionych blokach słowa (`<ins>`, `<del>` bez przekreślenia). Wynik: jedna strona HTML z CSS w środku (tryb jasny i ciemny) w pliku tymczasowym, otwierana przez `open`; widok „Źródło” to diff linii surowego tekstu na tej samej stronie. Proces kończy się po zapisaniu strony; plik tymczasowy sprząta się przy następnym otwarciu. W `AppModel.activate` pliki z rozszerzeniem `.md` idą do tego widoku (DES-VCS-060). | REQ-VCS-031, DEC-VCS-078, DEC-VCS-079, DEC-VCS-080 |
| DES-VCS-050 | Drzewo PROJEKT (DEC-VCS-089): `GitRepo.tracked_files()` (`git ls-files -z`, odczyt) wywoływane przy odświeżeniu tylko w widoku Projekt; `AppModel.project_files()` łączy pliki śledzone i Unversioned z ich zmianą (gdy plik jest w kilku grupach, liczy się ta z kopii roboczej: Conflicts, Changes, Unversioned, potem Staged). `FileList` buduje zagnieżdżone węzły folderów (klucz w osobnej grupie „projekt”), domyślnie zwinięte; zwinięty folder liczy zmiany w środku. Akcje: zmieniony plik jak w swojej grupie; niezmieniony przez `AppModel.open_file(path)` według typu (DES-VCS-060); „Otwórz w aplikacji” przez `AppModel.open_in_app` (`open`), „Pokaż w Finderze” przez `open -R`; polecenia przez wstrzykiwany `opener`, w Workerze, błąd w pasku błędu. Przeskok zaznaczenia (REQ-VCS-028) nie dotyczy drzewa: wiersz zostaje, zmienia się tylko jego kolor. | REQ-VCS-032, REQ-VCS-034, DEC-VCS-089, DEC-VCS-098 |
| DES-VCS-051 | Przełącznik „Widok” (DEC-VCS-092): `widgets.SegmentedControl` na `tk.Canvas` z wartościami z `theme.py` (tor 24 pt, pigułka 20 pt, cień jako szara kapsułka 1 pt niżej), kliknięcie wybiera pozycję, podpowiedzi przez `Tooltip`; te same pozycje jako radio w menu Widok. Zastępuje pole „Pokaż foldery”. | REQ-VCS-025, DEC-VCS-091, DEC-VCS-092 |
| DES-VCS-012 | Unstage: `git restore --staged -- <ścieżka>`; przy zmianie nazwy obie ścieżki. W repo bez commitów: `git rm --cached -- <ścieżka>`. | REQ-VCS-005, AT-VCS-009 |
| DES-VCS-013 | Commit: `git commit -F -`, wiadomość przez stdin, więc bez problemów z cudzysłowami i wieloma liniami. Hooki działają normalnie. | REQ-VCS-009–010 |
| DES-VCS-014 | Push: `git push`. Bez upstreamu narzędzie pyta, a po zgodzie wykonuje `git push -u origin HEAD`. | REQ-VCS-011–013 |
| DES-VCS-015 | Pull: `git pull --ff-only`. | REQ-VCS-020, DEC-VCS-014 |

### Szukaj w plikach (REQ-VCS-033)

Zależności idą do środka: `ui` zna `app.search`, `app.search` zna tylko port `TextSearcher` z `core.search`, a adapter `core.gitgrep` wybiera punkt startowy (`ui/main.py`). Nowy sposób szukania (np. indeks) to nowa implementacja portu, bez zmian w sesji i oknie.

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-052 | `core/search.py`, bez I/O i bez Tk. `SearchQuery(text, case_sensitive=False, whole_word=False, mask="")` (niezmienne): `extensions` z maski (podział na przecinkach, średnikach i białych znakach; bez „*.” i „.” na początku; małe litery; bez powtórzeń), `pathspecs` jako `:(glob,icase)**/*.<rozszerzenie>` ze znakami `*?[\` poprzedzonymi „\”, `pattern` jako `re` z `re.escape(text)`, `re.IGNORECASE` poza trybem wielkości liter, a przy całym słowie `(?<!\w)` przed frazą, która zaczyna się znakiem słowa, i `(?!\w)` za frazą, która się nim kończy (decyzja agenta: jak w PyCharmie, więc „foo(” też da się szukać jako całe słowo). `match_spans(text, query)` zwraca zakresy wszystkich trafień w linii; to jedno źródło prawdy dla filtra i podświetlenia. `clip_line(text, spans)` usuwa białe znaki z początku, a linię dłuższą niż 300 znaków tnie do 300 znaków od 40 znaków przed pierwszym trafieniem, z flagami cięcia z przodu i z tyłu, więc 500 trafień w pliku zminifikowanym nie zajmuje pamięci. `Match(path, line, text, spans, cut_start, cut_end)`, `SearchResult(matches, truncated)` z liczbą plików. Port `TextSearcher.search(repo, query, *, limit, cancelled) -> SearchResult`. | REQ-VCS-033, DEC-VCS-093 |
| DES-VCS-053 | `GitCli.stream(repo, *args)`: menedżer kontekstu z obiektem `GitStream`, który zwraca linie wyjścia, gdy git je wypisuje. To samo środowisko (odczyt, `GIT_OPTIONAL_LOCKS=0`), licznik wywołań i dziennik co `run` (wspólne przygotowanie, DES-VCS-001, DES-VCS-047). Stderr trafia do pliku tymczasowego, więc pełny potok stderr nie zablokuje gita. Wyjście z kontekstu przed końcem wyjścia kończy proces (SIGKILL i `wait`); limit 30 s (DES-VCS-003) kończy go zegarem. Po wyjściu `GitStream.result` to `GitResult` z kodem wyjścia i stderr (bez stdout) oraz `stopped`, gdy proces zakończył się na żądanie. | REQ-VCS-033, REQ-VCS-101, DES-VCS-001 |
| DES-VCS-054 | `core/gitgrep.py`, `GitGrepSearcher(git)`: `git grep -I -z -n --no-color -F [-i] -e <fraza> -- [pathspecs]` przez `GitCli.stream` (sprawdzone na git 2.47.1: rekord `ścieżka\0linia\0tekst\n`; `**/*.md` obejmuje katalog główny). `-i`, gdy wielkość liter nie ma znaczenia; bez `-w` (DEC-VCS-093). Ścieżka dekodowana z `surrogateescape` jak w `tracked_files`, tekst UTF-8 z `errors="replace"`; linia bez zakresu z `match_spans` jest pomijana, reszta przechodzi przez `clip_line`. Koniec po `limit` trafieniach (`truncated`) albo gdy `cancelled()` jest prawdą. Kod 1 to brak trafień; inny kod różny od 0, gdy proces nie został zatrzymany, daje `GitError`. | REQ-VCS-033, DEC-VCS-093 |
| DES-VCS-055 | `app/search.py`, `SearchSession` bez Tk, z wstrzykniętymi: `TextSearcher`, `Executor` (Worker), `later(ms, fn) -> anuluj` (w oknie `after`, w testach atrapa zegara), `repo() -> Path | None` i `open_match(path, line)`. `set_query` zapamiętuje zapytanie i planuje szukanie za 250 ms, anulując poprzednie plany; pusta fraza czyści wynik bez szukania. Każde szukanie ma numer i własny `threading.Event`: nowe szukanie i `close()` ustawiają zdarzenie poprzedniego (przerwanie gita), a wynik o starym numerze jest odrzucany. Klucz w Workerze `search:<numer>`, więc szukanie nie zajmuje repo. Stan: `query`, `result`, `searching`, `error`, `selected`; `move(krok)`, `open()` (przez `open_match`, potem `close()`), `subscribe`. Sesja żyje do zamknięcia vcs-lite i pamięta zapytanie (DEC-VCS-097); `start()` przy otwarciu okna szuka od nowa w aktualnie wybranym repo. `AppModel`: `selected_path`, `change_of(path)` (ta sama kolejność grup co drzewo PROJEKT, DES-VCS-050) dla koloru pliku, `open_match(path, line)`: `.md` przez `read(path, line=line)`, inne przez `open_file` (DEC-VCS-095). | REQ-VCS-033, DEC-VCS-094, DEC-VCS-095, DEC-VCS-097 |
| DES-VCS-056 | Przewinięcie strony Markdown do linii (DEC-VCS-095): `Block` dostaje zakres linii pliku (`line`, `end`, z `map` w `markdown-it-py`, z przesunięciem o front matter; poza porównaniem bloków). `mdpage --line N` w trybie czytania oznacza `id="hit"` i klasą `hit` ostatni blok, który zaczyna się najpóźniej w linii N; skrypt strony przewija go na środek po wczytaniu, a tło `hit` w kolorze akcentu znika w 2 s. `MarkdownDiffTool.at_line(N)` zwraca kopię narzędzia z `--line N`; `AppModel.read(path, line=N)` jej używa. | REQ-VCS-033, REQ-VCS-032, DEC-VCS-095, DES-VCS-049 |
| DES-VCS-057 | Okno E-04 (DEC-VCS-097). `ui/keys.py`: `DoubleShift(on_double, clock)` bez Tk: `press(keysym)`, `release(keysym)`, `other()`; samodzielne naciśnięcie to naciśnięcie i puszczenie Shift bez innego klawisza ani kliknięcia; dwa takie w odstępie do 350 ms (od puszczenia pierwszego do naciśnięcia drugiego) wywołują `on_double`. `MainWindow` podpina `<KeyPress>`, `<KeyRelease>` i `<ButtonPress>` okna głównego (`add="+"`) oraz menu Edycja → „Szukaj w plikach…” z ⌘⇧F; bez wybranego repo nic się nie dzieje. `ui/search_dialog.py`: `SearchDialog(tk.Toplevel)` jak E-02 (`transient`, `grab_set`), 720 × 420 nad oknem głównym; pole frazy `tk.Entry` w ramce, przełączniki `Toggle` na `tk.Canvas` ze skrótami ⌥⌘C i ⌥⌘W (z `break`, więc nic się nie wpisuje; zamiast ⌥C i ⌥W z makiety, bo na polskiej klawiaturze macOS ⌥C wpisuje „ć”; DEC-VCS-109), maska `tk.Entry`; `ResultList` na `tk.Canvas` (wiersze 24 pt, tło trafienia `hit`, plik, folder i numer linii z prawej, `elide_middle` folderu, `elide` linii); linia stanu; pasek błędu jak P3; teksty pustego pola i braku trafień. Fokus zostaje w polu frazy: ↑ ↓ przesuwają zaznaczenie, ↩ i dwuklik otwierają, Esc zamyka, podwójny Shift w oknie zaznacza frazę. Pole frazy z fokusem ma obrys 2 pt `accent` (ramka 1 pt i pierścień 1 pt wokół niej), bez fokusu 1 pt `control_border` na tle `panel` (UI-REFERENCE §10; decyzja agenta 2026-11-15: zdanie dopisane, gdy przegląd pokrycia pokazał, że obsługa fokusu wykonywała się tylko przy prawdziwym fokusie okna testowego). Pojedyncze kliknięcie zaznacza wynik pod wskaźnikiem; kliknięcie poniżej ostatniego wiersza niczego nie zmienia. Najechanie (UI-REFERENCE §10): wiersz pod wskaźnikiem ma tło `row_hover`, zawsze najwyżej jeden; zaznaczony zachowuje `accent_soft`; po wyjściu wskaźnika z listy żaden wiersz nie jest podświetlony (DEC-VCS-151). Okno tylko rysuje stan sesji i przekazuje zdarzenia. | REQ-VCS-033, DEC-VCS-097, DES-VCS-042, DEC-VCS-151 |

### Strony i pliki w przeglądarce (REQ-VCS-023, REQ-VCS-034)

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-058 | `core/pagekit.py`, wspólne dla stron w przeglądarce: paleta jasna i ciemna (DEC-VCS-082), wspólny CSS paska i karty, CSP (nic z pliku nie wykonuje się w przeglądarce), szablon strony, folder stron `PAGES` (`$TMPDIR/vcs-lite-md`) z zapisem strony i sprzątaniem plików i folderów starszych niż doba, `keep_copy(bytes, name)` (wersja spoza kopii roboczej jako plik w podfolderze `PAGES`), wspólne argumenty procesu (`--theme`, `--no-open`, `--read`, `--line`). `mdpage` i `textpage` z niego korzystają (DRY). | REQ-VCS-023, REQ-VCS-034, DES-VCS-049 |
| DES-VCS-059 | `core/textpage.py`, osobny proces `python -m vcs_lite.core.textpage <lewa> <prawa> <tytuł lewej> <tytuł prawej> [--read] [--line N] [--theme …] [--no-open]` (wzorzec E-05, DEC-VCS-103, DEC-VCS-107). Obie strony sprawdza DES-VCS-008; binarna albo ponad 2 MB: komunikat „Brak podglądu zmian” z rozmiarami (P16c). Diff: `difflib.SequenceMatcher` na liniach; bloki `equal` to wiersze bez zmian, zwijane poza 3 liniami kontekstu („⋯ N niezmienionych linii”); `replace` paruje linie po kolei jako zmienione (słowa: `SequenceMatcher` na tokenach słów, spacji i znaków, `<ins>` i `<del>` jak DEC-VCS-087), nadmiar jako usunięte albo dodane; `delete` i `insert` z zakreskowaną drugą stroną. Strona pusta z tytułem kończącym się „(pusty)” daje jedną kolumnę ze znaczkiem „nowy plik” albo „usunięty plik” (P16b). Bez różnic: „Bez zmian w treści”. Długie linie zawijane w kolumnie (DEC-VCS-108). `--read`: jedna kolumna bez oznaczeń, `--line N` oznacza wiersz `id="hit"` i przewija do niego. Tekst zawsze escapowany. `TextDiffTool` i `TextReader` w `core/pageview.py`. | REQ-VCS-023, REQ-VCS-007, REQ-VCS-008, REQ-VCS-034, DEC-VCS-103, DEC-VCS-105 |
| DES-VCS-060 | Wybór sposobu otwarcia w jednym miejscu: `core/filekind.py` (`kind_of(path)`: markdown, image, pdf, other po rozszerzeniu, bez wielkości liter; `is_text(path)`: plik zwykły do 2 MB bez NUL w pierwszych 8000 bajtach). `AppModel.activate(change)`: markdown → `MarkdownDiffTool`; image i pdf → `show` strony prawej według T-VCS-01, a przy usunięciu lewej (bajty przez `keep_copy`, kopia robocza wprost); inne → `TextDiffTool`. `AppModel.open_file(path, line=None)` dla niezmienionych plików i trafień: markdown → czytanie (z `line`), image i pdf → `show`, tekst → `TextReader` (z `line`), inne → `open`; `open_match` to `open_file`. `core/browser.py`: `default_browser()` pyta macOS (`NSWorkspace.URLForApplicationToOpenURL` przez `osascript -l JavaScript`, OBS-VCS-013), `show(path)` wykonuje `open -a <przeglądarka> <plik>`, a gdy przeglądarki nie da się ustalić, `open <plik>`; wstrzykiwany do `AppModel` jako `browser`. `FileList`: podpowiedź „dwuklik pokaż” dla obrazków i PDF w grupach zmian; menu „Otwórz w aplikacji” (`open`) dla plików istniejących w kopii roboczej. Menu Widok → „Motyw stron w przeglądarce” (DEC-VCS-107). Domyślne narzędzia stron, które buduje `AppModel` (diff lewo–prawo, diff Markdown, czytanie Markdown, czytanie tekstu), czytają motyw z ustawień przy każdym otwarciu: zmiana w menu działa od następnej strony bez restartu; motyw systemowy nie dodaje `--theme` (DEC-VCS-083, DEC-VCS-151). | REQ-VCS-034, REQ-VCS-023, REQ-VCS-032, REQ-VCS-033, DEC-VCS-098, DEC-VCS-100, DEC-VCS-101, DEC-VCS-083, DEC-VCS-151 |
| DES-VCS-063 | Adres zdalnego repo do schowka (REQ-VCS-035): `GitRepo.remote_url()` czyta `git remote -v` (odczyt, bez sieci), bierze adresy `(fetch)`, wybiera `origin`, a bez niego pierwszy według kolejności gita; brak zdalnego daje `None`; wynik przechodzi przez `absolute_url`, potem przez `https_url`. `https_url(url)` (DEC-VCS-115): `ssh://`, `git+ssh://`, `ssh+git://` i `git://` (`urllib.parse.urlsplit`) oraz styl scp dają `https://<host><ścieżka>` bez użytkownika i portu (ścieżka scp dostaje „/” na początku); `https://` i `http://` tracą tylko użytkownika i hasło (port zostaje); ścieżka na dysku i `file://` bez zmian. `absolute_url(url, repo)`: adres z `://`, ścieżka bezwzględna i adres w stylu scp (`host:ścieżka`, dwukropek przed pierwszym „/”) zostają bez zmian, ścieżka względna jest liczona od katalogu repo (`os.path.normpath`, bez rozwijania dowiązań). `AppModel.copy_remote_url(name, copy=…, missing=…)` czyta adres w wątku roboczym (klucz `<repo>:remote`, więc nie blokuje operacji na repo) i po powrocie wywołuje `copy(url)` albo `missing()`; repo bez `.git` i błąd gita dają `missing()`; wybrane repo się nie zmienia. `RepoSidebar(on_copy=…)`: `<Button-2>` i `<Button-3>` na wierszu wywołują `on_copy(nazwa)`, poza wierszami nic. `MainWindow(clipboard=…)`: domyślnie `clipboard_clear` i `clipboard_append` Tk (testy podają atrapę, żeby nie ruszać schowka użytkownika); `missing` to `bell()`. | REQ-VCS-035, DEC-VCS-113, DEC-VCS-114, DEC-VCS-115 |
| DES-VCS-064 | `core/log.py`, wartości bez I/O: `Ref(kind, name)` (`local`, `remote`, `tag`, `head` dla odłączonego HEAD; `current` dla gałęzi z `HEAD ->`), `Commit(hash, parents, author, email, time, refs, subject)`, `CommitFile(status, path, old_path)`, `CommitDetails(commit, body, files)`, `LogQuery(scope, text)`, `LogPage(commits, more)`. Czyste parsery: `parse_log(bytes)` (rekordy rozdzielone NUL, pola rozdzielone `%x1f`), `parse_refs(text)` (H-07), `parse_name_status(bytes)` (`-z`, `R<score>` z dwiema ścieżkami). Port `HistoryReader` (Protocol). | REQ-VCS-037, REQ-VCS-040 |
| DES-VCS-065 | `core/gitlog.py`, `GitLog(git)` portu `HistoryReader`: `page(repo, query, skip)` = `git log --topo-order -z --decorate=full --format=… -n 501 --skip <n>` z `--branches --remotes --tags` i `HEAD` tylko gdy HEAD istnieje (H-02–H-04; 501-szy commit mówi, że jest następna strona); `count(repo, query)` = `git rev-list --count`; `unpushed(repo)` = `git rev-list @{u}..HEAD` (brak upstreamu: pusty zbiór); `filtered(repo, query)` = suma `--grep -i -F` i `--author -i -F` (dwa wywołania, bo razem dają iloczyn, OBS-VCS-015) i `rev-parse --verify <prefiks>^{commit}`, od najnowszego, najwyżej 500 (H-44); `details(repo, hash)` = `git show -s --format=%B` i `git diff-tree -r -z -M --name-status --root --no-commit-id` (merge: `<hash>^1 <hash>`, H-45). Git tylko przez `GitCli.run(read_only=True)`. | REQ-VCS-037, REQ-VCS-039, REQ-VCS-040 |
| DES-VCS-066 | `core/graph.py`, `GraphLayout`: stan to lista torów (hash, na który tor czeka, i kolor) oraz licznik kolorów; `extend(commits) → list[GraphRow]` przetwarza commity po kolei według H-20–H-31 i zachowuje stan między stronami (H-32). `GraphRow(column, color, lanes_above, lanes_below, joins, forks)`: tylko numery kolumn i kolorów, bez współrzędnych ekranu; `joins` to tory, które kończą się na commicie (H-21), `forks` to łuki do torów rodziców (H-24, H-25). Przycięcie do 8 kolumn (H-33) i brak linii przy filtrze (H-34) robi widok, nie układ. Funkcja czysta: ta sama lista daje ten sam wynik (H-35). Krawędzie (DEC-VCS-123): `Edge(from_row, from_col, lane, to_row, to_col, color)` od commita do rodzica przez kolumnę toru; zamknięte trafiają do `GraphLayout.edges` w wierszu rodzica (także dodatkowe wejścia merge do toru, który już czekał), otwarte daje `open_edges()` (rodzic jeszcze niewczytany, biegną do dołu listy). | REQ-VCS-038, DEC-VCS-123 |
| DES-VCS-067 | `app/history.py`, `HistorySession(reader, executor, *, later, model)`, jak `SearchSession`: obserwuje `AppModel` i czyta historię, gdy zmienia się para (wybrane repo, `RepoView.refreshes`) (H-41); klucze Workera `history:<numer>`, wynik starszego numeru odrzucany (H-43); opóźnienie filtra 250 ms (H-44); zachowanie zaznaczenia po hashu (H-42); `more()` dokłada stronę i graf (H-06, H-32); `select`, `move`, `open_file(file)`, `commit_url()`; `subscribe`. Daty i liczebniki (H-48, H-49) jako czyste funkcje. | REQ-VCS-037, REQ-VCS-039 |
| DES-VCS-068 | Refaktoryzacja przed historią (DEC-VCS-119): `app/opening.py`, `PageOpener` przejmuje z `AppModel` wybór strony według typu pliku (`activate`, `open_file`, `_show_change`, `_read`, `_show`, `_compare`), `AppModel` deleguje bez zmiany zachowania; `commit_file(place, commit, file)` otwiera plik commita: pierwszy rodzic ↔ commit przez `GitRepo.blob`, strona pusta dla pliku dodanego albo usuniętego, tytuły z krótkim hashem albo „(pusty)”; bez odświeżania repo po obejrzeniu (H-46). `GitRepo.blob(rev, path)` czyta plik z dowolnego commita; `content(side, path)` korzysta z niego dla HEAD i indeksu. | REQ-VCS-040, REQ-VCS-023, REQ-VCS-034 |
| DES-VCS-069 | Układ okna E-06 (DEC-VCS-118): `MainWindow._build` składa `tk.PanedWindow` pionowy z dwoma panelami: góra (pasek boczny na pełną wysokość i prawa kolumna: lista plików nad panelem commita) i `HistoryPanel`; `minsize` 220 i 120; po puszczeniu granicy wysokość historii trafia do `Settings.history_height` (domyślnie 240) przez `AppModel`. Okno startowe 1100 × 820 (`ui/main.py`). Nagłówek historii jako uchwyt (DEC-VCS-121): naciśnięcie na nagłówku zapamiętuje wysokość i położenie kursora, ruch ustawia granicę `sash_place` na wysokość `clamp_history(start − przesunięcie)`, puszczenie zapisuje ją jak po przeciągnięciu granicy; `<Motion>` nad granicą (`identify`) i `<Enter>`/`<Leave>` nagłówka przełączają kolor uchwytu (`seg_thumb_edge` ↔ `accent`). Korekta DEC-VCS-131 (decyzja agenta): korzenie obu paneli mają jawny kursor arrow, żeby dzieci nie dziedziczyły tymczasowego kursora PanedWindow. Niedragowane kontrolki w nagłówku również odcinają dziedziczenie ↕; Entry/Text zachowują xterm, linki hand2. Bez globalnego przechwytywania myszy, ingerencji w prywatny stan Tcl, dodatkowego timera i zmian natywnego przeciągania. | REQ-VCS-036, DEC-VCS-121 |
| DES-VCS-070 | `ui/history_panel.py`: `HistoryPanel` (nagłówek: tytuł, pole filtra z tekstem zastępczym, `SegmentedControl` zakresu, licznik), `CommitList` (Canvas; wiersz 24 pt; rysuje tylko wiersze w widoku, kropki z `GraphRow` (kolumna 16 pt, kropka 8 pt, merge pusta w środku, zaznaczony 10 pt) i krawędzie przecinające widok z `edge_paths(edge)`: krzywa Béziera `smooth="raw"` na całą wysokość wiersza przy zmianie kolumny, prosta w kolumnie toru (DEC-VCS-123); etykiety jako chipy E-06), `CommitView` (szczegóły i pliki; kolory i skracanie z listy plików), menu commita z `prepare_menu` jak w liście plików. Strzałki ↑ ↓ w liście commitów przesuwają zaznaczenie o jeden commit, nie dalej niż pierwszy i ostatni wczytany, i przewijają listę tak, żeby zaznaczony był widoczny. Najechanie (UI-REFERENCE §12): wiersz pod wskaźnikiem ma tło `row_hover` na pełną szerokość, zawsze najwyżej jeden; zaznaczony zachowuje `accent_soft`; po wyjściu wskaźnika z listy żaden wiersz nie jest podświetlony (DEC-VCS-151). | REQ-VCS-036, REQ-VCS-037, REQ-VCS-038, REQ-VCS-040, DEC-VCS-151 |
| DES-VCS-071 | Historia ścieżki (DEC-VCS-124): `LogQuery.path` i `LogQuery.folder`; `GitLog.page` dla pliku czyta `git log --follow --name-status -z --format=%x1e<format> -- :(literal)<plik>` (rekord zaczyna się od 0x1e; wpis `--name-status` daje nazwę pliku w tym commicie), dla folderu `-- :(literal)<folder>/` bez `--follow`; najwyżej 5000 commitów, bez stron (H-54); `LogPage.paths` mapuje hash na `CommitFile` pliku. `HistorySession.show_path(path, folder)`, `clear_path()`, zmiana repo czyści ścieżkę (H-52); `path_change(commit)` daje plik do diffu (H-55). „Pokaż historię”: `FileList(on_show_history=…)` w menu grup i drzewa PROJEKT (nieaktywne dla Unversioned, H-56), menu plików w `CommitView`; znacznik w nagłówku jako `Pill` w `accent_soft` z „✕”. | REQ-VCS-041, DEC-VCS-124 |
| DES-VCS-072 | `core/changes.py`: wartości LineStats, ChangeDetails, TimeGroup; sortowanie po nanosekundach malejąco i ścieżce, podział przerwa > 300 s lub rozpiętość > 900 s; nieznane czasy osobno. Format wieku z podanym zegarem, zakres dymka w lokalnej strefie. | REQ-VCS-042, REQ-VCS-043, DEC-VCS-127 |
| DES-VCS-073 | `core/gitdetails.py`: GitChangeReader czyta metadane lstat raz na ścieżkę i numstat -z przez GitCli(read_only=True), bez ext-diff/textconv. Dwa zbiorcze diffy bez rename; dla staged R/C porównuje blob HEAD:orig z :path, aby rename nie liczył całego pliku. Unversioned strumieniowo z obsługą symlinków. RepoView przechowuje wynik po (grupa, ścieżka); AppModel pobiera go w istniejącym Workerze razem ze statusem i podmienia atomowo. Błąd numstat nie ukrywa statusu, lecz daje opis przy liczniku. | REQ-VCS-042, REQ-VCS-043 |
| DES-VCS-074 | FileList w widoku changes ma nagłówek 28 pt, separatory 24 pt poza ListRow (nie zaznaczają się). Etykieta względna i cienka linia; dymek na Canvas przy kursorze. Liczby w stałych polach 54+8+54 pt, 16 pt od brzegu; font mono 12, add/del i szare zera. Nazwy i podpowiedzi dostają pozostałe miejsce, poniżej 650 pt podpowiedź tylko w dymku. Rysowanie korzysta tylko z RepoView, bez I/O. Wiek przy odświeżeniu/odrysowaniu, bez dodatkowego timera; dokładny zakres nie zmienia się w bezczynności. | REQ-VCS-042, REQ-VCS-043, REQ-VCS-028, DEC-VCS-127 |
| DES-VCS-075 | FileList zachowuje pełny model wierszy i zaznaczenie, lecz Canvas zawiera tylko wiersze i separatory przecinające widok z zapasem jednego wiersza. Wyszukiwanie zakresu po pozycjach wierszy; przewijanie (także programowe), zmiana rozmiaru i skok klawiaturą odrysowują nowy obszar. Brak pomiarów fontów i tworzenia obiektów Tk dla tysięcy niewidocznych wierszy. Ta sama reguła obejmuje CommitView w panelu Historii: commit z 3000 plików nie może tworzyć 3000 tekstów ani mierzyć ich fontów przy każdym resize/hover. Pełne pozycje plików pozostają dostępne dla menu i dwukliku, a yscrollcommand odrysowuje także skoki programowe i skrócenie listy. Zmiana wyglądu nie jest potrzebna. | REQ-VCS-105, REQ-VCS-042, REQ-VCS-028 |
| DES-VCS-076 | Pomiar DES-VCS-034 utrzymuje okno topmost przez cały przebieg, sprawdza ismapped/viewable i stan topmost. Parametr liczby zmian i tryb interakcji pozwalają uruchomić oddzielny test 3000 plików. Osobny proces, izolowane repo/ustawienia, wspólne sprzątanie i timeout. Decyzja agenta: test wywołuje produkcyjne handlery myszy/klawiatury bezpośrednio, potem rzeczywiste update; syntetyczne klawisze są zależne od fokusu systemu nawet przy topmost. Sprawdza wynik wyboru i hover. Okno pomiarowe ma pierwszy bindtag blokujący fizyczne zdarzenia myszy/klawiatury (także Enter/Leave), aby aktywność pulpitu nie zerowała skryptowego hover ani nie przewijała Historii; nie blokuje Configure/Expose, timerów, Workera ani rysowania. Zwykła aplikacja bez tej izolacji. Puls 20 ms mierzy największą przerwę także przy renderowaniu i odświeżeniu; metryki interakcji obejmują update (obsługa zdarzenia i odrysowanie), a oczekiwanie na pracę w tle jest osobną metryką operation_s z limitem 2 s. Puls działa przez obie fazy; wolny Git nie jest automatycznie blokadą GUI. Liczba obiektów Canvas jest raportowana; test dodatkowo sprawdza stały budżet widocznych obiektów. Topmost dotyczy tylko pomiarów, nie normalnej aplikacji. | REQ-VCS-105, REQ-VCS-100, REQ-VCS-102, DEC-VCS-128 |
| DES-VCS-077 | CommitView przechowuje selected_path dla kontekstu (repo, hash commita); klik/dwuklik/menu wybierają plik, hover ma osobny stan. Tło zaznaczenia accent_soft ma pierwszeństwo przed row_hover, znany wzorzec zaznaczenia bez nowego układu (decyzja agenta). Przy zmianie kontekstu zeruje wybór i przewinięcie. HistorySession podczas odświeżenia tego samego commita zachowuje niezmienne CommitDetails zamiast publikować pośrednie details=None; brak kurczenia scrollregion i skoku na początek. Nowe metadane commita zastępują referencję w szczegółach; inny commit pobiera szczegóły normalnie. | REQ-VCS-044, DEC-VCS-129 |
| DES-VCS-078 | Wspólny mały ScrollPane używa grid dla treści i ttk.Scrollbar; rezerwuje natywną szerokość, tor z pady=6. Łączy yview i yscrollcommand, komponuje powiadomienie o viewport z istniejącą wirtualizacją (bez pętli zwrotnej). Scrollregion list wirtualnych wynika z pełnego modelu, nie bbox obiektów. Nagłówki repo i Zmian są osobnymi stałymi obszarami wysokości 28 px. Historia ma jedną ramę i linię pod nagłówkiem. Bez nowych wywołań Git, odpytywania ani update w obsłudze zdarzeń. Decyzja agenta: brak poziomych pasków — tekst zawijany, ścieżki skracane jak dotąd. | REQ-VCS-045, DEC-VCS-130 |
| DES-VCS-079 | CommitDetails zawiera mapę LineStats po ścieżce. GitLog.details odczytuje zbiorcze diff-tree --numstat -z -M dla tych samych stron co lista plików, bez ext-diff/textconv; wspólny parser numstat i renderer liczb z FileList. Błąd statystyk daje „—”, zachowując listę. Wiersze B/E/F używają draw_compact_counts z rezerwacją miejsca przed skracaniem nazw; hint tylko w szerokim panelu. Renderowane tylko widoczne wiersze, odczyt w istniejącym Workerze, brak Git per plik. GitLog.commit_totals odczytuje sumy całych commitów jednym git log --numstat na stronę, z pierwszym rodzicem; HistorySession przekazuje mapę hash → (dodane, usunięte) do E, także przy filtrowaniu i stronicowaniu. Binarne nie zwiększają sumy tekstowej; brak wpisu oznacza unknown. F sumuje komplet znanych statystyk plików, inaczej pokazuje —. Decyzja agenta: konsolidacja przyjętego zakresu bez nowej makiety. | REQ-VCS-040, DEC-VCS-132 |

### Współbieżność i odświeżanie

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-016 | Worker uruchamia każdą operację w osobnym wątku i oznacza repo jako zajęte (stan W TOKU). Druga operacja na zajętym repo jest odrzucana, a w interfejsie i tak jest nieaktywna. Porównanie w zewnętrznym narzędziu ma osobny klucz (repo, grupa, plik), więc repo pozostaje dostępne, dopóki okno diffu jest otwarte. Każda operacja zapamiętuje repo wybrane w chwili kliknięcia (REQ-VCS-021), a nie w chwili wykonania. | REQ-VCS-016, S-VCS-01 |
| DES-VCS-017 | Wyniki wracają przez `queue.Queue`. Wątek Tk sprawdza kolejkę przez `after(50)` **tylko wtedy, gdy trwa jakaś operacja**. W bezczynności nie działa żaden timer. Klucz pozostaje zajęty do chwili oddania wyniku przez `drain()`, dlatego `on_done` może bezpiecznie zlecić następną operację na tym samym repo (np. push po commicie); `drain()` oddaje także wyniki, które skończyły się w trakcie opróżniania kolejki. | REQ-VCS-101 |
| DES-VCS-018 | Odświeżanie: po każdej operacji; po powrocie fokusu z innej aplikacji (`<FocusIn>` okna, gdy wcześniej fokus opuścił aplikację, DEC-VCS-059; z opóźnieniem 300 ms, żeby kilka zdarzeń nie wywołało kilku odświeżeń); przyciskiem Refresh. Przenoszenie fokusu między elementami okna nie odświeża. Na fokus odświeżane są liczniki wszystkich repo obserwowanych, a pełny stan tylko wybranego. | REQ-VCS-015, REQ-VCS-002 |

### Ustawienia i stan

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-019 | Ustawienia w `~/Library/Application Support/vcs-lite/settings.json`: `{"rootdir": "~/PycharmProjects", "repos": ["byte-brewery", …], "external_diff_tool": [...]}` (polecenie wtyczki narzędzia diffu, DES-VCS-037; zapisywane tylko, gdy ustawione). Dawny klucz `diff_tool` (Beyond Compare) nie jest czytany (DEC-VCS-106). `rootdir` jest zapisywany z `~` i rozwijany przy użyciu. Brak pliku albo brak klucza oznacza wartości domyślne. Uszkodzony plik albo wartość złego typu daje błąd z komunikatem zamiast cichego wyzerowania wyboru. Zapis atomowy: plik tymczasowy, potem `os.replace`. Nic nie jest zapisywane w repozytoriach. | REQ-VCS-001, REQ-VCS-017 |
| DES-VCS-020 | Skan: `os.scandir(rootdir)`, tylko bezpośrednie podkatalogi. Katalogi zaczynające się od kropki są pomijane. Repo to katalog, w którym istnieje `.git`, jako katalog albo plik (worktree). Pozostałe są pomijane. | REQ-VCS-001, DEC-VCS-007, DEC-VCS-016, DEC-VCS-027, DEC-VCS-136 |
| DES-VCS-021 | Szkice wiadomości: słownik w `AppModel`, kluczem jest repo. Nie są zapisywane na dysk. | REQ-VCS-022, DEC-VCS-020 |

### Interfejs (Tk)

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-042 | Wygląd okna według wzorca `docs/ui-reference/UI-REFERENCE.md` (DEC-VCS-045): tokeny kolorów, typografia, wymiary i stany w jednym module `ui/theme.py`; widżety biorą wartości wyłącznie z niego. Odstępstwa tylko z tabeli „Przybliżenia w Tk”. Widżety według DEC-VCS-047: pasek boczny, chipy, liczniki, kwadraty statusu i lista plików na `tk.Canvas` i `PhotoImage`. Przyciski to natywne `tk.Button` z `highlightbackground` w kolorze rodzica; `ttk.Button` w aqua maluje swoje otoczenie kolorem tła okna systemu i zostawia widoczny prostokąt (zrzut użytkownika 2026-10-22). Przycisk Commit jest przyciskiem domyślnym tylko wtedy, gdy commit jest możliwy (decyzja agenta 2026-10-22: aqua w Tk 8.6 maluje nieaktywny przycisk domyślny na niebiesko, gdy okno nie jest aktywne, np. przy otwartym oknie Repozytoria). | REQ-VCS-103, DEC-VCS-045, DEC-VCS-047, DEC-VCS-136, E-01 |
| DES-VCS-043 | `AppModel` podaje nazwę trwającej operacji (P4) i nazwę operacji, która się nie powiodła, razem z treścią od gita (P3); komunikat można zamknąć. Podaje też czas ostatniego odświeżenia wybranego repo dla paska stanu. Treść pytania o upstream według P9. | DEC-VCS-049, REQ-VCS-010, REQ-VCS-016, REQ-VCS-013 |
| DES-VCS-089 | Ograniczenie ruchu (UI-REFERENCE §8 P4): `ui/main.reduce_motion()` czyta ustawienie macOS „Ogranicz ruch” (`defaults read com.apple.universalaccess reduceMotion`; wartość `1` włącza, każda inna odpowiedź, błąd albo przekroczenie 2 s wyłącza) raz przy starcie i przekazuje je do `MainWindow`. Włączone: pasek postępu w czasie operacji ma pełną szerokość paska narzędzi już przy pierwszej operacji po starcie, bez animacji i bez timera; wyłączone: odcinek 30 % szerokości przesuwa się od lewej do prawej w 1,2 s. Po operacji pasek znika (DEC-VCS-151). | REQ-VCS-016, DEC-VCS-049, DEC-VCS-151 |
| DES-VCS-090 | Podpowiedź `widgets.Tooltip(widget, text, follow_pointer=False)`: tekst pochodzi z funkcji czytanej w chwili pokazania; pokazuje się po 500 ms spoczynku wskaźnika nad elementem jako mała `tk.Toplevel` bez ramki (UI-REFERENCE §8), pod elementem albo, przy `follow_pointer`, przy wskaźniku, zawsze w granicach ekranu; znika po wyjściu wskaźnika. Przy `follow_pointer` ruch wskaźnika, kliknięcie i kółko chowają podpowiedź, a ruch odlicza 500 ms od nowa. Funkcja zwracająca pusty tekst albo `None` oznacza brak podpowiedzi (np. przycisk aktywny bez przyczyny blokady) (DEC-VCS-151). | REQ-VCS-016, REQ-VCS-019, DEC-VCS-049, DEC-VCS-151 |
| DES-VCS-045 | Lista plików po DEC-VCS-052–056: bez kwadratów statusu, kolor nazwy według statusu, wiersze 24 pt, folder za nazwą. Widok folderów budowany w warstwie `ui` z `AppModel.files(group)`: jeden węzeł na katalog nadrzędny pliku, stan zwinięcia w pamięci okna. Widok listy w `Settings.list_view` (`changes`, `folders`, `project`), zapisywany przez `SettingsStore`; dawne `show_folders: true` czytane jako `folders` (DEC-VCS-091). Pusta grupa STAGED (DEC-VCS-076): nagłówek z liczbą 0 i szary wiersz podpowiedzi rysowany poza listą wierszy plików, więc zaznaczanie i klawiatura go nie widzą. Operacja na folderze: `AppModel.toggle_folder(group, folder)` wywołuje jedno `git add -- <pliki>` albo `git restore --staged -- <pliki>` dla wszystkich plików folderu w grupie. Szczegóły: DEC-VCS-057, UI-REFERENCE.md §9. | REQ-VCS-025, REQ-VCS-026, REQ-VCS-003, DEC-VCS-057, DEC-VCS-052, DEC-VCS-053, DEC-VCS-054, DEC-VCS-076 |
| DES-VCS-022 | Układ E-01 według P21 (DEC-VCS-118, DEC-VCS-133): pasek narzędzi u góry, pasek stanu na samym dole. Pionowy `tk.PanedWindow` dzieli część górną od historii repo E + F. Część górna: lista repozytoriów A o stałej szerokości 230 na pełną jej wysokość oraz poziomy `tk.PanedWindow` z kolumną listy zmian B nad panelem commita D i zwijanym notatnikiem C wyrównanym z F. Bez panelu diffu (DEC-VCS-035). Wymiary według wzorca (DES-VCS-042). | REQ-VCS-002, REQ-VCS-046, REQ-VCS-103, E-01, DEC-VCS-015, DEC-VCS-136 |
| DES-VCS-023 | `RepoList`: `ttk.Treeview` z kolumnami nazwa, gałąź, liczba zmian. Repo NIEDOSTĘPNE jest wyszarzone. Wygląd elementu repo i stanów według wzorca (DES-VCS-042). | REQ-VCS-002, REQ-VCS-018 |
| DES-VCS-024 | `FileTree`: `ttk.Treeview` z węzłami grup i plikami. Stage i unstage: spacja lub menu kontekstowe; dwuklik lub Enter otwiera porównanie (DEC-VCS-040). Plik w obu grupach to dwa osobne wiersze. Po spacji zaznaczenie przechodzi według REQ-VCS-028: plan (grupa, pliki opuszczające grupę, kolejne i poprzednie pliki) powstaje przy naciśnięciu, a wykonuje się przy pierwszym odrysowaniu, gdy repo nie jest już zajęte. Zaznaczanie wielu wierszy (REQ-VCS-029): zbiór zaznaczonych kluczy, kotwica zakresu i bieżący wiersz (`selected_key`); bieżący wiersz spoza zaznaczenia ma ramkę 1 pt w `accent`. Zwykłe kliknięcie na wierszu z wielokrotnego zaznaczenia zwęża zaznaczenie dopiero po czasie dwukliku (500 ms), żeby dwuklik porównał plik bez gubienia zaznaczenia. Spacja na wielu: `AppModel.toggle_many(group, changes)`, jedno `git add` albo `git restore --staged`. Menu kontekstowe (DEC-VCS-040, DEC-VCS-073): prawy przycisk albo kliknięcie dwoma palcami (`<Button-2>`, `<Button-3>`); na wierszu spoza zaznaczenia najpierw zaznacza tylko ten wiersz. Pozycje Stage (N), Unstage (N), Oznacz jako rozwiązany i Porównaj wywołują to samo co spacja i Enter, więc obowiązują te same reguły (REQ-VCS-028, REQ-VCS-029); nieaktywne pozycje są widoczne. „(N)” tylko gdy dotyczy więcej niż jednego pliku (decyzja agenta). Pozycje menu liczy `FileList.prepare_menu`, osobno od wyświetlenia, bo `tk_popup` na macOS uruchamia modalną pętlę. Grupy, kwadraty statusu i podpowiedzi według wzorca (DES-VCS-042). | REQ-VCS-003, REQ-VCS-005, REQ-VCS-028, REQ-VCS-029 |
| DES-VCS-025 | WYCOFANE (DEC-VCS-035): wbudowany `DiffView` na dwóch `tk.Text`. | REQ-VCS-006 |
| DES-VCS-026 | `CommitBar`: wieloliniowe pole wiadomości oraz przyciski z nazwą repo („Commit do byte-brewery”), Commit & Push, Pull i Refresh. Aktywność przycisków liczy `AppModel`. Skróty: ⌘1–⌘9, ⌘↩, ⌘⇧↩. Przyczynę nieaktywności przycisku Commit podaje `AppModel.commit_disabled_reason` (np. konflikt, brak Staged, pusta wiadomość; REQ-VCS-019). Commit & Push najpierw robi commit, a dopiero potem pyta o ustawienie upstreamu (kolejność UC-VCS-06, krok 3a); odmowa zostawia commit bez pusha (REQ-VCS-013). Układ panelu commita, tekst zastępczy i linia przyczyny według wzorca (DES-VCS-042). | REQ-VCS-009, REQ-VCS-021–022 |
| DES-VCS-027 | WYCOFANE (DEC-VCS-035): kolory wbudowanego diffu. Tryb ciemny i tak poza v1, DEC-VCS-028. | DEC-VCS-028 |

### Zewnętrzne narzędzie diffu

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-036 | Port `ExternalDiffTool` w `core/difftool.py` (`typing.Protocol`): `open(left: Path, right: Path, left_title: str, right_title: str) -> RunningDiff`. Warstwa `app` zna tylko port. Adaptery: strony w przeglądarce (`PageTool` w `core/pageview.py`: `MarkdownDiffTool`, `TextDiffTool`, DES-VCS-049, DES-VCS-059) i wtyczka `CommandTemplateDiffTool` (DES-VCS-037). Konkretne adaptery składa punkt startowy (`AppModel.from_settings`, `ui/main.py`) na podstawie ustawień (wzorce Plugin i Separated Interface, DEC-VCS-106). | REQ-VCS-023, DEC-VCS-024, DEC-VCS-106 |
| DES-VCS-037 | Wtyczka `CommandTemplateDiffTool`: polecenie jako lista argumentów z polami `{left}`, `{right}`, `{left_title}`, `{right_title}`, zapisana w `settings.json` pod `external_diff_tool`. Domyślnie brak (wtyczka wyłączona); bez domyślnego narzędzia, listy gotowych narzędzi i okna ustawień (Yagni, DEC-VCS-106). Gdy jest ustawiona, `AppModel.has_external_tool` jest prawdą, a menu kontekstowe zmienionego pliku ma „Porównaj w narzędziu zewnętrznym” (`AppModel.activate(change, external=True)`). | REQ-VCS-023, DEC-VCS-106 |
| DES-VCS-038 | Strony z gita (HEAD, indeks) trafiają do plików tymczasowych tylko do odczytu (`0o444`). Strona z kopii roboczej to prawdziwa ścieżka. Pliki tymczasowe mają nazwę oryginalnego pliku (w katalogach `left/` i `right/`), żeby narzędzie rozpoznało typ pliku. Wątek Worker czeka na zakończenie procesu (strona w przeglądarce kończy się po zapisaniu, wtyczka może czekać na zamknięcie swojego okna), a potem usuwa pliki tymczasowe, także gdy proces nie wystartował, i odświeża repo. | REQ-VCS-017, REQ-VCS-023 |
| DES-VCS-039 | Gdy proces strony albo polecenie wtyczki nie istnieje albo kończy się błędem, narzędzie pokazuje komunikat ze ścieżką i stderr. Błąd to: proces nie wystartował albo zakończył się kodem różnym od 0 z niepustym stderr. Sam kod różny od 0 nie jest błędem, bo narzędzia diffu tak sygnalizują, że pliki się różnią. | REQ-VCS-023 |

DES-VCS-036–039 wchodzą do v1. Od DEC-VCS-102 porównanie odbywa się w przeglądarce, a Beyond Compare nie jest używany; strona jest tylko do odczytu (DEC-VCS-104).

### Kontrola weryfikacji (REQ-VCS-208–211)

Projekt dla [Kontroli weryfikacji](SPEC.md#kontrola-weryfikacji--przyjęte-2026-11-11). Zasada nadrzędna DES-VCS-081: logika jako czyste funkcje na prostych danych, wejście i wyjście tylko na brzegu. Każda reguła ma kontrakt (wejście, wyjście, format komunikatu), który testy sprawdzają wprost. Zgłoszenie ma postać `<miejsce>: <ID reguły>: <opis>`, np. `test_x.py::test_des_vcs_027_y: REQ-VCS-208: DES-VCS-027 jest WYCOFANE`; listy zgłoszeń są posortowane, więc wynik jest powtarzalny.

#### Komponenty i zależności

```mermaid
flowchart TB
    subgraph PY["pytest — każdy przebieg, poniżej 1 s"]
        TT["test_traceability.py"]
        TO["test_oracle_rules.py"]
        TD["test_doc_links.py"]
        TG["test_coverage_gaps.py"]
        TR["test_coverage_review.py"]
        TC["test_check_verified.py"]
    end
    subgraph VER["tests/verification — bez vcs_lite i bez coverage; odczyt tylko w corpus, doc_sources i trace_file"]
        CO["corpus<br/>wczytanie korpusu"]
        GR["trace_graph<br/>relacje ID"]
        RU["trace_rules<br/>REQ-VCS-200–208"]
        MA["trace_matrix<br/>TRACE.md"]
        OR["oracle_rules<br/>REQ-VCS-211"]
        DL["doc_links<br/>REQ-VCS-209"]
        DS["doc_sources<br/>odczyt docs/ i indeksu git"]
        TF["trace_file<br/>oczekiwany TRACE.md, porównanie"]
        CG["coverage_gaps<br/>REQ-VCS-210"]
    end
    subgraph EDGE["brzeg — efekty uboczne"]
        TOOL["tools/coverage_review.py<br/>przebieg, raport, kod wyjścia"]
        GEN["tools/write_trace.py<br/>jedyny zapis TRACE.md"]
        CV["tools/check_verified.py<br/>trailery Verified, git do odczytu"]
        CD["coverage_data<br/>adapter pliku .coverage"]
    end
    TT --> CO & GR & RU & MA
    TO --> CO & OR
    TD --> DS --> DL
    TT --> TF
    GEN --> TF
    TF --> CO & RU & MA & DS
    TG --> CG
    TR --> TOOL
    RU --> GR --> CO
    MA --> GR
    OR --> CO
    TOOL --> CD & CG
    TOOL --> LIB[("coverage run / coverage json<br/>jako procesy")]
    TC --> CV
    CV --> GIT[("git log, git rev-parse<br/>jako procesy")]
    CD --> JSON[("raport JSON")]
```

| ID | Projekt | Powiązanie |
|---|---|---|
| DES-VCS-082 | Moduły i reguła zależności według diagramu. `tests/traceability.py` dzieli się na `corpus` (wczytanie dokumentów, testów i modułów), `trace_graph` (relacje: `covered_reqs`, `req_to_tests`, `module_ids` i pokrewne), `trace_rules` (sprawdzenia REQ-VCS-200–208) i `trace_matrix` (tekst `TRACE.md`) w pakiecie `tests/verification/`, a do tego moduł czytający `trace_file` (oczekiwany tekst `TRACE.md` z ostrzeżeniami i porównanie z plikiem, wspólne dla testu i generatora, DES-VCS-040); `test_traceability.py` zostaje w miejscu, bo tę ścieżkę wskazują WSPOLPRACA i REQ-VCS-207. Decyzja agenta: czwarty moduł `trace_graph`, bo relacji używają zarówno reguły, jak i macierz; bez niego jedna z nich zależałaby od drugiej. Reguła zależności: moduły `tests/verification/` nie importują `vcs_lite` (kod produktu czytają jako tekst i AST, bez wykonywania) ani `coverage`; adapter `coverage_data` czyta raport JSON, który narzędzie tworzy poleceniem `coverage json` (decyzja agenta 2026-11-12: wtedy żaden moduł pakietu nie zależy od biblioteki pomiaru). Zapis plików i uruchamianie procesów tylko w testach (pliki w katalogu tymczasowym) i w narzędziach `tools/`: `coverage_review.py`, `write_trace.py`, jedyny zapis `docs/TRACE.md` (DEC-VCS-145), oraz `check_verified.py`, który uruchamia git tylko do odczytu (DES-VCS-088); wyjątek: adapter odczytu `doc_sources` wywołuje `git ls-files`, które tylko czyta indeks (decyzja agenta 2026-11-12, jak odczyt plików w `corpus`). Odczyt plików tylko w `corpus`, `doc_sources` i `trace_file`. Decyzja agenta 2026-11-12 (F2.1): osobny moduł `trace_file`, bo funkcja wspólna dla testu i generatora czyta korpus i dokumenty, a `trace_matrix` ma zostać czystym renderowaniem; `TDD_STARTED` przeniesiony do `trace_file`, bo narzędzie nie importuje modułu testów. | REQ-VCS-208–211, DEC-VCS-139, DEC-VCS-145 |
| DES-VCS-083 | REQ-VCS-208 w `trace_rules.check_208(corpus) -> list[str]`. Dla każdego testu z ID: zgłoszenie, gdy ID testu jest ZASTĄPIONE albo WYCOFANE, albo gdy zbiór REQ osiągalnych z ID nie zawiera żadnego REQ obowiązującego. Osiągalne REQ jak w `covered_reqs` (samo REQ, tagi AT, REQ wymienione w definicji ID, REQ wymieniające ID), z tym że definicja DES WYCOFANE nie daje drogi. Test o nazwie bez ID albo z ID niezdefiniowanym pozostaje w REQ-VCS-204 i nie jest zgłaszany drugi raz. | REQ-VCS-208 |
| DES-VCS-084 | REQ-VCS-211 w `oracle_rules.tests_without_oracle(sources: Mapping[str, str]) -> list[str]`, gdzie klucz to ścieżka pliku w `tests/`, a wartość jego tekst. Funkcja ma wyrocznię, gdy jej ciało zawiera `assert`, wywołanie `raises`, `warns` albo `fail` (także jako `pytest.raises` i w `with`), albo wywołanie funkcji o nazwie, która ma wyrocznię. Zbiór funkcji z wyrocznią liczony jest do punktu stałego po wszystkich funkcjach z `tests/` (testy, `conftest.py`, `world.py`, moduły pomocnicze). Decyzja agenta: dopasowanie po nazwie, nie po imporcie; możliwe fałszywe uznanie przy dwóch funkcjach o tej samej nazwie jest akceptowane, bo reguła ma wyłapywać testy bez żadnego sprawdzenia. Zgłaszane są tylko testy w rozumieniu pytest: funkcje `test_…` w plikach `test_*.py` (także w podkatalogach); funkcje pomocnicze z innych plików, nawet o nazwie `test_…`, tylko użyczają wyroczni. | REQ-VCS-211 |
| DES-VCS-085 | REQ-VCS-209 w `doc_links.check(files, texts, start, exceptions, outside_exists) -> DocReport(errors, warnings)`; odczyt w adapterze `doc_sources` (`doc_files`, `read_texts`, `check_docs`). `files`: ścieżki względem `docs/`, w kopii roboczej z `git ls-files`, a poza repozytorium (kopia indeksu) wszystkie pliki katalogu. `texts`: treść plików `.md` i `.html`. Odsyłacze: markdown `[tekst](cel)` i atrybuty `href`/`src` w obu rodzajach plików; w Markdown poza blokami kodu i fragmentami w odwrotnych apostrofach, w HTML poza `<script>`. Pomijany każdy cel ze schematem (`http:`, `https:`, `mailto:`, `data:` i inne). Cel dekodowany z `%`, bez części `?…`; cel poza `docs/`, ale w repozytorium, musi istnieć i nie jest dalej przeglądany; cel poza repozytorium nie należy do commita, więc jak adres zewnętrzny nie jest sprawdzany (decyzja agenta 2026-11-12: w wyeksportowanej kopii indeksu wynik byłby inny niż w kopii roboczej). O dopuszczalności celu decyduje adapter (`outside_ok`). Plik z zepsutą kotwicą jest osiągalny, a błędem jest sama kotwica. Kotwica w pliku `.md`: identyfikator nagłówka według reguły GitHub (małe litery, usunięte znaki inne niż litery, cyfry, spacja, `-` i `_`, spacje na `-`, powtórzenia z przyrostkiem `-1`, `-2`; tekst fragmentów kodu zostaje, nagłówki w blokach kodu się nie liczą); w obu rodzajach plików także atrybut `id` lub `name`. Osiągalność: przejście po odsyłaczach od `PROMPT-STARTOWY.md` przez pliki `.md` i `.html`; inne pliki są liśćmi. Błędy: zepsuty odsyłacz, zepsuta kotwica, plik nieosiągalny bez wyjątku. Ostrzeżenia (do sekcji „Ostrzeżenia” w `TRACE.md`): wyjątek dla pliku osiągalnego albo nieistniejącego. Wyjątki: tabela „Wyjątki osiągalności dokumentów” poniżej. Ostrzeżenia trafiają do `TRACE.md` przez generator `tools/write_trace.py` (wspólna funkcja `trace_file.expected_matrix`, DES-VCS-040), a `test_req_vcs_207_matrix_is_current` porównuje je razem z resztą macierzy. Decyzja agenta 2026-11-12: przykładowe odnośniki w makiecie E-03 (`a.md`, `a2.md`, `b.md`, `b2.md`) wskazują `https://example.invalid/…`, bo pokazują zmianę celu odnośnika, a nie pliki repo; wygląd bez zmian. | REQ-VCS-209 |
| DES-VCS-086 | REQ-VCS-210 w `coverage_gaps.analyse(coverage, sources, register) -> GapReport`. Funkcja to definicja `def` z kwalifikowaną nazwą (`Klasa.metoda`, `funkcja.wewnętrzna`) i zbiorem linii instrukcji ciała: bez docstringu i bez ciał zagnieżdżonych definicji (sam nagłówek zagnieżdżonego `def`/`class` należy do funkcji zewnętrznej). Funkcja niewykonana: żadna linia instrukcji nie jest w zbiorze wykonanych linii. Ograniczenie pomiaru liniami: funkcja jednolinijkowa (ciało w linii `def`) uchodzi za wykonaną, bo `def` wykonuje się przy imporcie; 2026-11-12 takie są tylko porty abstrakcyjne, które i tak są pomijane. Wyłączone: funkcje abstrakcyjne, czyli ciało złożone tylko z docstringu, `pass`, `...` lub `raise NotImplementedError` (porty Protocol). Odwołania do nazwy: wystąpienia całego słowa w tekstach `src/`, `tests/` i `tools/` poza linią własnej definicji. Rozstrzygnięcie według tabeli decyzyjnej T-VCS-02. `# pragma: no cover` nie wyłącza funkcji z analizy, bo analiza używa własnych zakresów z AST. | REQ-VCS-210 |
| DES-VCS-087 | REQ-VCS-210: przebieg `tools/coverage_review.py --root <packages/vcs_lite kopii> --out <katalog poza kopią> --version <opis wersji> --tree <skrót drzewa indeksu> --repo <repozytorium>` według diagramu sekwencji (`--tree`, `--repo`, zgodność kopii z indeksem, pola wersji w raporcie i `trailer.txt`: DES-VCS-088); uruchamiany jest skrypt z tej samej kopii, bo importuje jej pakiet `tests/verification`. `--out` musi nie istnieć albo być pustym katalogiem, inaczej błąd wywołania; narzędzie niczego w nim nie usuwa (decyzja agenta 2026-11-12, DEC-VCS-143, PW-02: wyniki poprzedniego przebiegu nie mogą zostać odczytane jako bieżące, a usuwanie plików w katalogu wskazanym przez użytkownika byłoby działaniem nieodwracalnym). Wyniki w `--out`: `pytest.log`, `.coverage`, `coverage-json.log`, `coverage.json`, `raport.md`, `trailer.txt`. Konfiguracja `[tool.coverage.run]` w `pyproject.toml`: `branch = true`, `source_pkgs = ["vcs_lite"]`; bez `parallel` i `patch`, bo procesy potomne nie są mierzone (DEC-VCS-140); plik danych w katalogu wyjściowym. Pytest: `-p no:cacheprovider -q tests`, `PYTHONPATH=src`, pełny log do pliku. Funkcje wykonywane tylko w procesie potomnym (np. `vcs_lite/ui/main.py:main`) są w analizie niewykonane i wymagają wpisu ANALIZA z dowodem albo testu w procesie. Okno w pomiarze pamięci i w testach wydajności działa w osobnym procesie, więc zostaje bez instrumentacji. Przebieg „fail-closed” (DEC-VCS-143): niezerowy kod `coverage json`, brak pliku `coverage.json` po nim albo plik nieczytelny (niepoprawny JSON, brak oczekiwanego klucza, inna struktura) to awaria pomiaru — `raport.md` opisuje awarię i odsyła do `coverage-json.log`, luk się nie rozstrzyga. Kody wyjścia: 0 suita zaliczona i brak blokad, 1 suita niezaliczona (raport powstaje, ale luki nie są rozstrzygane), 2 błąd wywołania (`argparse`: brak argumentu, `--out` wewnątrz kopii, `--out` niepusty, `--tree` niebędący skrótem), 3 suita zaliczona i są blokady, 5 kopia niezgodna z indeksem (DES-VCS-088; suita nie startuje), 4 awaria pomiaru (decyzja agenta 2026-11-12: osobny kod, bo awaria narzędzia wymaga innego działania niż niezaliczona suita; nieczytelny raport też daje 4, a nie nieobsłużony wyjątek, bo ten kończyłby proces kodem 1 Pythona, czyli kodem „suita niezaliczona”). Raport `raport.md`: wersja, drzewo indeksu, wersje Pythona, pytest i coverage, podsumowanie pytest, trailer, zakres, czas przebiegu, blokady, kandydaci na kod martwy, luki zarejestrowane, wpisy nieaktualne, a dla każdego modułu liczba instrukcji, linii niewykonanych i gałęzi częściowych. | REQ-VCS-210, REQ-VCS-100, REQ-VCS-105, DEC-VCS-140 |
| DES-VCS-088 | REQ-VCS-210, DEC-VCS-142 (PW-01, PW-11): wynik przeglądu pokrycia przypięty do wersji i sprawdzalny po fakcie. **Skrót drzewa:** wywołujący liczy `git write-tree` w repozytorium przed `git checkout-index` (kopia nie jest repozytorium) i przekazuje go wymaganym argumentem `--tree` narzędzia `tools/coverage_review.py`. Poprawny skrót to 40 albo 64 znaki `0-9a-f` (SHA-1 albo SHA-256), małymi literami; inny to błąd wywołania z kodem 2, zanim narzędzie uruchomi procesy albo utworzy `--out`. **Zgodność kopii z indeksem (DEC-VCS-156, zastępuje zdanie „narzędzie nie sprawdza zgodności skrótu z kopią”):** wymagany argument `--repo <repozytorium>` i opcjonalny `--package` (ścieżka pakietu od korzenia repozytorium, domyślnie `packages/vcs_lite`; `--root` musi się nią kończyć, inaczej kod 2). Przed uruchomieniem suity narzędzie sprawdza, że (1) `git -C <repo> write-tree` daje `--tree`, czyli indeks nie zmienił się od eksportu (polecenie zapisuje tylko obiekt drzewa, nie zmienia indeksu ani gałęzi), (2) każdy plik pakietu z `git ls-tree -r <tree> -- <pakiet>/` istnieje w kopii i ma ten sam skrót obiektu (liczony z treści pliku, dla dowiązania z jego celu), (3) w pakiecie kopii nie ma pliku spoza drzewa, poza katalogami `__pycache__` (tworzy je import pakietu `tests/verification` przez samo narzędzie, zanim sprawdzenie ruszy; wykryte przy pierwszym przebiegu na prawdziwym repozytorium). Niezgodność albo błąd gita: kod 5, `raport.md` z wersją, drzewem i listą różnic (najwyżej 20, potem liczba pozostałych), bez `trailer.txt`; suita nie startuje. Decyzja agenta 2026-11-15: narzędzie sprawdza kopię, zamiast samo ją eksportować, bo działa z kopii, którą sprawdza (importuje jej `tests/verification`); skutek jest ten sam — wyniku nie da się przypiąć do drzewa innego niż sprawdzone. Zgodność z commitem sprawdza polecenie niżej; obejmuje ono commity zmieniające `src/`, `tests/` albo `tools/` pakietu. **Raport:** `raport.md` w każdym wariancie (kody 0, 1, 3 i 4) ma pola `Drzewo indeksu`, `Python` (`platform.python_version()` interpretera narzędzia, który uruchamia też `coverage` i pytest), `pytest` i `coverage` (`importlib.metadata.version`; brak pakietu to „brak”, nie wyjątek, bo wyjątek kończyłby proces kodem 1), `Podsumowanie pytest` i `Trailer`. Podsumowanie to ostatnia niepusta linia `pytest.log` bez obramowania `=`, jeśli ma postać podsumowania pytest: `<n> <stan>[, <n> <stan>…] in <s>s` albo `no tests ran in <s>s`, z opcjonalnym `(g:mm:ss)`. Liczba testów to liczba przy `passed`, a 0, gdy linia jej nie ma. Gdy ostatnia linia nie jest podsumowaniem (pusty log, przerwany przebieg), raport mówi „nie odczytano”, a liczba to `?`; kod wyjścia się nie zmienia (decyzja agenta: kod wynika z kodu pytest i z analizy, a brak liczby jest jawny w raporcie i trailerze). **Trailer:** narzędzie zapisuje w `--out` plik `trailer.txt` z jedną linią `Verified: coverage_review=<kod> tests=<liczba zaliczonych albo ?> tree=<skrót>` przy każdym kodzie oprócz 2, żeby wynik różny od 0 też był jawny. Wywołujący wkleja ją do ostatniego akapitu komunikatu commita, razem z pozostałymi trailerami, bo git rozpoznaje trailery tylko w ostatnim akapicie. **Polecenie sprawdzające:** `tools/check_verified.py --range <A..B> [--repo <repozytorium>] [--package <ścieżka pakietu>]`, domyślnie bieżący katalog i `packages/vcs_lite`. Sprawdza commity zakresu, które zmieniają `<pakiet>/src/` albo `<pakiet>/tests/` (ścieżki względem korzenia repozytorium; `git log --reverse <A..B> -- <ścieżki>`), od najstarszego; pozostałe pomija. Dla każdego: dokładnie jeden trailer `Verified` (`%(trailers:key=Verified,valueonly)`), wartość w postaci `coverage_review=<kod> tests=<n albo ?> tree=<skrót>`, `coverage_review=0` i `tree` równe drzewu commita (`%T`, to samo co `git rev-parse <commit>^{tree}`). Wypisuje jedną linię na naruszenie, `<krótki sha>: DES-VCS-088: <opis>`, commit po commicie; opisy: `brak trailera Verified`, `liczba trailerów Verified: <n>, oczekiwano jednego`, `nieczytelny trailer Verified: <wartość>`, `coverage_review=<kod>, oczekiwano 0`, `tree=<skrót> różne od drzewa commita <skrót>`. Na stderr jedna linia z liczbą commitów sprawdzonych i pominiętych oraz naruszeń. Kody: 0 bez naruszeń, 1 przy naruszeniach, 2 przy błędnym wywołaniu (brak `--range`, zakres nie w postaci `A..B`, nieznana wersja, `--repo` poza repozytorium) albo błędzie gita, z komunikatem na stderr. Ścieżki pakietu przekazywane są z magią `:(top)`, więc liczą się od korzenia także wtedy, gdy `--repo` wskazuje podkatalog. Git tylko do odczytu (`rev-parse`, `rev-list --count`, `log`) z `GIT_OPTIONAL_LOCKS=0` i `-c log.showSignature=false`, żeby ustawienie użytkownika nie wstawiło podpisów do wyniku. Skrót drzewa indeksu równa się drzewu commita tylko wtedy, gdy commit zawiera dokładnie stan indeksu z chwili przeglądu. Commit `git commit -- <ścieżki>` przy indeksie z innymi zmianami, zmiana tych ścieżek w kopii roboczej po przeglądzie albo dodanie plików po przeglądzie daje inne drzewo i polecenie zgłasza rozbieżność; to zamierzone, bo przegląd nie dotyczył zatwierdzonej wersji. Decyzja agenta 2026-11-12: zakres ścieżek przez `--package` z domyślną wartością z układu repozytorium, a nie z położenia skryptu, bo narzędzie działa też z kopii i na repozytorium testowym, gdzie położenie skryptu nie wskazuje pakietu; trailer w osobnym pliku, bo wklejenie gotowej linii nie wymaga przepisywania liczb z raportu. | REQ-VCS-210, DEC-VCS-142 |

#### Przebieg pomiaru pokrycia

```mermaid
sequenceDiagram
    actor A as Agent
    participant R as coverage_review
    participant P as pytest pod coverage
    participant D as coverage_data
    participant G as coverage_gaps
    Note over A: git write-tree w repozytorium, potem git checkout-index do kopii (DES-VCS-088)
    A->>R: --root kopii indeksu, --out, --version, --tree, --repo
    R->>R: git write-tree w --repo równe --tree, pliki pakietu w kopii równe drzewu
    alt indeks albo kopia różni się od drzewa
        R-->>A: raport.md z różnicami, bez trailer.txt, kod wyjścia 5
    end
    R->>P: coverage run -m pytest tests (PYTHONPATH=src)
    Note over P: procesy potomne (mdpage, textpage, okno pomiarów) bez pomiaru, DEC-VCS-140
    P-->>R: kod wyjścia, pełny log, plik danych
    R->>R: coverage json -o coverage.json
    alt kod ≠ 0, brak albo nieczytelny coverage.json
        R-->>A: raport.md (awaria pomiaru), trailer.txt, coverage-json.log, kod wyjścia 4
    end
    R->>D: raport JSON
    D-->>R: wykonane linie, linie niewykonane i gałęzie częściowe per moduł
    R->>G: dane pokrycia, teksty src/tests/tools, rejestr POKRYCIE.md
    G-->>R: GapReport
    R-->>A: raport.md z drzewem, wersjami i podsumowaniem pytest, trailer.txt, log, kod wyjścia 0, 1 albo 3
    Note over A: linia z trailer.txt w komunikacie commita; tools/check_verified.py porównuje tree z drzewem commita
```

#### T-VCS-02 — rozstrzygnięcie funkcji w analizie luk

Tabela realizuje REQ-VCS-210 w `coverage_gaps.analyse` (DES-VCS-086). Kolejność wierszy jest kolejnością sprawdzania; pierwszy pasujący rozstrzyga.

| Warunek | Wpis w `POKRYCIE.md` | Wynik | Blokuje |
|---|---|---|---|
| wpis z nieznaną kategorią, pustym uzasadnieniem lub dowodem, błędnym symbolem albo drugi wpis tego samego symbolu | dowolny | błąd rejestru | tak |
| wpis dla symbolu, którego nie ma w kodzie | poprawny | wpis nieaktualny | nie |
| funkcja abstrakcyjna | brak | pominięta | nie |
| funkcja abstrakcyjna | jest | wpis nieaktualny | nie |
| funkcja wykonana | brak | w porządku | nie |
| funkcja wykonana | jest | wpis nieaktualny | nie |
| funkcja niewykonana | ANALIZA lub DEZAKTYWOWANY | luka zarejestrowana | nie |
| funkcja niewykonana, bez odwołań do nazwy | brak | kandydat na kod martwy | tak |
| funkcja niewykonana, z odwołaniami | brak | luka bez rozstrzygnięcia | tak |

Rejestr [`docs/POKRYCIE.md`](POKRYCIE.md): pierwsza tabela z nagłówkiem „Symbol”, `| Symbol | Kategoria | Uzasadnienie | Dowód |`. Symbol to ścieżka modułu względem `src/` i kwalifikowana nazwa, np. `vcs_lite/ui/main.py:main`; klucz po nazwie, nie po linii, więc wpis przeżywa przesunięcia kodu. Dowód to odsyłacz do kroku MANUAL-UI, DES albo DEC. Kategorie trwałe tylko dwie; brak testu, brak w wymaganiach i kod martwy rozstrzyga się w przyroście, nie w rejestrze.

#### Cykl życia luki

```mermaid
stateDiagram-v2
    [*] --> Wykryta: funkcja niewykonana bez wpisu
    state "Brak w wymaganiach" as Spec
    state "Usunięta" as Usunieta
    Wykryta --> Pokryta: dopisany test
    Wykryta --> Usunieta: kod martwy usunięty
    Wykryta --> Zarejestrowana: wpis ANALIZA lub DEZAKTYWOWANY
    Wykryta --> Spec: decyzja użytkownika (CCIR)
    Spec --> Pokryta: REQ, DES, test, kod
    Zarejestrowana --> Nieaktualna: funkcja wykonana albo usunięta
    Nieaktualna --> [*]: wpis usunięty z rejestru
    Pokryta --> [*]
    Usunieta --> [*]
```

#### Wyjątki osiągalności dokumentów

| Ścieżka | Powód |
|---|---|

Lista jest pusta: w etapie 4 każdy plik `docs/` dostał odsyłacz tam, gdzie był już wymieniony z nazwy. Nowy wyjątek wymaga powodu; wyjątek dla pliku osiągalnego albo nieistniejącego jest ostrzeżeniem.

#### Plan testów (VER-VCS-026)

Techniki projektowania testów:

| Technika | Zastosowanie |
|---|---|
| Test charakteryzujący (*golden master*) | etap 2: podział `traceability.py` bez zmiany zachowania, dowodem `TRACE.md` bajt w bajt |
| Test architektury | reguła zależności DES-VCS-082, rozszerzany o każdy nowy moduł |
| Klasy równoważności i wartości brzegowe | reguły REQ-VCS-208, REQ-VCS-209, REQ-VCS-211: po jednym przypadku na klasę wejścia (zgłoszenie / brak zgłoszenia) i na granicę (np. ciało abstrakcyjne z jedną instrukcją więcej) |
| Testowanie tabeli decyzyjnej | jeden test na każdy wiersz T-VCS-02 i test pierwszeństwa wierszy |
| Testowanie przejść stanów | każde przejście cyklu życia luki ma test (mapa niżej) |
| Test reguły na prawdziwym repo | każda szybka reguła przechodzi na bieżących dokumentach, testach i kodzie |
| Atrapa procesu | `coverage_review` bez prawdziwej suity: atrapa uruchamiania pytest i gotowe dane pokrycia |

**Czerwony z właściwego powodu.** Najpierw powstaje szkielet funkcji reguły zwracający pustą listę (albo pusty raport); test oblewa na asercji o treści zgłoszenia, nie na `ImportError` ani `AttributeError`. Log z tą porażką jest dowodem przyrostu. Każde zgłoszenie jest sprawdzane pełnym tekstem w formacie `<miejsce>: <ID reguły>: <opis>`.

**Etap 2 — podział `tests/traceability.py`** (`tests/test_traceability.py`)

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| test porównawczy: stary `tests/traceability.py` z HEAD i nowe moduły na tym samym korpusie | prawdziwe repo po podziale | identyczne wyniki `check_200`–`check_206`, `req_to_tests`, korpus i tekst macierzy (z ostrzeżeniem i bez); wszystkie dotychczasowe testy REQ-VCS-200–207 przechodzą bez zmiany asercji. Decyzja agenta: dowód DEC-VCS-139 jako porównanie kodu na tym samym korpusie, bo nowe testy architektury same zmieniają `TRACE.md`; [wynik](experiments/trace-split-20261112/golden.log), [skrypt](experiments/trace-split-20261112/golden.py), [czerwony log](experiments/trace-split-20261112/red.log) |
| `test_des_vcs_082_verification_modules_import_neither_product_nor_coverage` | AST modułów `tests/verification/` | brak importu `vcs_lite` i `coverage` poza `coverage_data`; oblewa na przykładowym module z takim importem |

**Etap 3 — REQ-VCS-208** (`tests/test_traceability.py`)

| Test | Wejście (mały korpus) | Oczekiwany wynik |
|---|---|---|
| `test_req_vcs_208_checker_reports_test_of_withdrawn_design` | test `test_des_vcs_…` na DES WYCOFANE | jedno zgłoszenie z nazwą testu i ID |
| `test_req_vcs_208_checker_reports_test_of_superseded_requirement` | test `test_req_vcs_…` na REQ ZASTĄPIONE | jedno zgłoszenie |
| `test_req_vcs_208_checker_reports_design_without_requirement` | DES wskazujący tylko DEC | jedno zgłoszenie |
| `test_req_vcs_208_checker_reports_id_reaching_only_superseded_requirements` | VER wskazujący tylko REQ ZASTĄPIONE | jedno zgłoszenie |
| `test_req_vcs_208_checker_accepts_every_kind_of_path` (parametryzowany) | drogi: wprost REQ, tag AT, DES → REQ, REQ wymieniające ID, T → REQ | brak zgłoszeń |
| `test_req_vcs_208_checker_leaves_undefined_ids_to_req_vcs_204` | test na ID niezdefiniowane | brak zgłoszenia REQ-VCS-208, jest zgłoszenie REQ-VCS-204 |
| `test_req_vcs_208_tests_reach_a_live_requirement` | prawdziwe repo | brak zgłoszeń |

**Etap 3 — REQ-VCS-211** (`tests/test_oracle_rules.py`)

| Test | Wejście (teksty plików) | Oczekiwany wynik |
|---|---|---|
| `test_req_vcs_211_checker_reports_test_without_oracle` | test z samymi wywołaniami | jedno zgłoszenie |
| `test_req_vcs_211_checker_accepts_direct_oracles` (parametryzowany) | `assert`; `pytest.raises` w `with`; `raises(...)`; `pytest.warns`; `pytest.fail` | brak zgłoszeń |
| `test_req_vcs_211_checker_accepts_oracle_in_helper_chain` | test → pomocnik w innym pliku → pomocnik z `assert` | brak zgłoszeń |
| `test_req_vcs_211_checker_reports_helper_chain_without_oracle` | test → pomocnik → pomocnik bez wyroczni | jedno zgłoszenie |
| `test_req_vcs_211_checker_reports_only_test_functions` | pomocnik bez wyroczni, nie `test_…` | brak zgłoszeń |
| `test_req_vcs_211_tests_have_an_oracle` | prawdziwe repo | brak zgłoszeń |

**Etap 4 — REQ-VCS-209** (`tests/test_doc_links.py`)

| Test | Wejście (mały zestaw dokumentów) | Oczekiwany wynik |
|---|---|---|
| `test_req_vcs_209_checker_reports_missing_file` | odsyłacz do nieistniejącego pliku | błąd z plikiem źródłowym i celem |
| `test_req_vcs_209_checker_reports_missing_anchor` | kotwica bez nagłówka | błąd |
| `test_des_vcs_085_anchor_follows_github_rule` (parametryzowany) | nagłówki z półpauzą i myślnikiem (`--`), polskimi literami, nawiasami, kropką, powtórzeniem (`-1`) | kotwica uznana |
| `test_des_vcs_085_repeated_heading_gets_a_number` | dwa nagłówki „Wynik” | `wynik` i `wynik-1` uznane, `wynik-2` błędem |
| `test_des_vcs_085_html_anchor_is_id_or_name` | `id=` i `name=` w `.html` | kotwica uznana |
| `test_des_vcs_085_links_in_code_are_ignored` | odsyłacz w bloku kodu i w odwrotnych apostrofach | brak błędu |
| `test_des_vcs_085_external_schemes_are_skipped` | `http`, `https`, `mailto`, `data` | brak błędu |
| `test_des_vcs_085_percent_encoded_target_is_decoded` | `%20` w ścieżce | cel znaleziony |
| `test_des_vcs_085_target_outside_docs_must_exist_but_is_not_followed` | `../src/x.py` istniejący i nieistniejący; odsyłacze w pliku spoza `docs/` | błąd tylko dla nieistniejącego; plik spoza `docs/` nie poszerza osiągalności |
| `test_des_vcs_085_relative_links_resolve_from_the_linking_file` | odsyłacze z pliku w podkatalogu, także `../` z kotwicą | brak błędu |
| `test_req_vcs_209_checker_reports_unreachable_file` | plik bez odsyłacza | błąd |
| `test_des_vcs_085_non_text_files_are_leaves` | obraz osiągalny przez `src=` | osiągalny, nieprzeglądany |
| `test_req_vcs_209_exception_with_reason_accepts_unreachable_file` | wyjątek z powodem | brak błędu |
| `test_req_vcs_209_exception_without_reason_is_an_error` | wyjątek z pustym powodem | błąd |
| `test_des_vcs_085_needless_exception_is_a_warning` (parametryzowany) | wyjątek dla pliku osiągalnego; dla pliku nieistniejącego | ostrzeżenie, nie błąd |
| `test_des_vcs_085_exceptions_are_read_from_the_design_table` | sekcja z tabelą, wiersz z pustym powodem, tabela poza sekcją | tylko wiersze tabeli z sekcji, odwrotne apostrofy usunięte |
| `test_des_vcs_085_warnings_appear_in_the_matrix` | ostrzeżenie dokumentu | wiersz w sekcji „Ostrzeżenia” `TRACE.md` |
| `test_des_vcs_085_file_list_comes_from_index_or_directory` | repo git z plikiem nieśledzonym; katalog bez `.git` | w repo plik nieśledzony pominięty; bez repo wszystkie pliki |
| `test_des_vcs_085_targets_beyond_the_repository_are_not_checked` | odsyłacze do pliku w repozytorium, brakującego w repozytorium i poza repozytorium | błąd tylko dla brakującego w repozytorium |
| `test_req_vcs_209_docs_are_reachable_and_links_resolve` | prawdziwe repo | brak błędów |

**Etap 5 — REQ-VCS-210, analiza** (`tests/test_coverage_gaps.py`)

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_t_vcs_02_malformed_entry_is_a_register_error` (parametryzowany) | nieznana kategoria; puste uzasadnienie; pusty dowód; symbol bez dwukropka; zdublowany symbol | błąd rejestru, blokada |
| `test_t_vcs_02_malformed_entry_wins_over_missing_symbol` | wadliwy wpis dla nieistniejącej funkcji | błąd rejestru, nie wpis nieaktualny (pierwszy pasujący wiersz) |
| `test_t_vcs_02_entry_for_missing_symbol_is_stale` | poprawny wpis dla nieistniejącej funkcji | wpis nieaktualny, bez blokady |
| `test_t_vcs_02_abstract_function_is_skipped` (parametryzowany) | ciało: sam docstring; `pass`; `...`; `raise NotImplementedError` | pominięta |
| `test_t_vcs_02_entry_for_abstract_function_is_stale` | wpis dla funkcji abstrakcyjnej | wpis nieaktualny, bez blokady |
| `test_des_vcs_086_body_with_one_more_statement_is_not_abstract` | `...` i druga instrukcja | analizowana |
| `test_t_vcs_02_executed_function_without_entry_is_fine` | funkcja wykonana | brak wyniku |
| `test_t_vcs_02_entry_for_executed_function_is_stale` | funkcja wykonana z wpisem | wpis nieaktualny, bez blokady |
| `test_t_vcs_02_registered_gap_does_not_block` (parametryzowany) | niewykonana; ANALIZA; DEZAKTYWOWANY | luka zarejestrowana |
| `test_t_vcs_02_unreferenced_unexecuted_function_is_a_dead_code_candidate` | niewykonana, nazwa bez odwołań | kandydat na kod martwy, blokada |
| `test_t_vcs_02_referenced_unexecuted_function_is_an_unresolved_gap` | niewykonana, z odwołaniem | luka bez rozstrzygnięcia, blokada |
| `test_des_vcs_086_qualified_names` | metoda, funkcja zagnieżdżona, metoda klasy zagnieżdżonej | `Klasa.metoda`, `f.g`, `A.B.m` |
| `test_des_vcs_086_nested_header_belongs_to_outer_function` | wykonany tylko nagłówek zagnieżdżonego `def` | zewnętrzna wykonana, wewnętrzna niewykonana |
| `test_des_vcs_086_docstring_is_not_a_statement` | wykonana tylko linia docstringu | niewykonana |
| `test_des_vcs_086_references_are_whole_words_outside_own_definition` | `show` przy `_show`, `shows`, `self.show`, sama definicja | liczone tylko całe słowa poza definicją |
| `test_des_vcs_086_pragma_no_cover_does_not_hide_a_function` | `# pragma: no cover` przy niewykonanej funkcji | nadal luka |
| `test_des_vcs_086_register_symbol_format` | `vcs_lite/ui/main.py:main`, `…:Klasa.metoda`, symbol bez dwukropka | dwa poprawne, jeden błąd rejestru |
| `test_des_vcs_086_removed_function_leaves_no_result` | funkcja usunięta, bez wpisu | brak jakiegokolwiek wyniku |
| `test_req_vcs_210_register_is_well_formed` | prawdziwy `docs/POKRYCIE.md` i źródła `src/` | brak błędów rejestru i wpisów dla nieistniejących symboli (bez danych pokrycia) |

**Etap 5 — REQ-VCS-210, przebieg** (`tests/test_coverage_review.py`)

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_des_vcs_087_adapter_reads_lines_from_a_data_file` | mały moduł wykonany przez API `coverage` (bez konfiguracji repo) w katalogu tymczasowym, raport JSON | wykonane linie, linie niewykonane i gałęzie częściowe zgodne z modułem |
| `test_des_vcs_087_exit_codes` (parametryzowany) | atrapa pytest: zaliczona bez blokad; niezaliczona; zaliczona z blokadą; zaliczona, `coverage json` z kodem 1 | 0; 1 bez rozstrzygania luk; 3; 4 |
| `test_des_vcs_087_invalid_arguments_exit_2` | brak `--root`; `--out` wewnątrz kopii | 2 |
| `test_des_vcs_087_out_must_be_new_or_empty` (parametryzowany) | `--out` z pełnym `coverage.json` poprzedniego przebiegu; `--out` z podkatalogiem; `--out` będący plikiem; osobno pusty katalog | 2 bez uruchamiania procesów, zawartość nietknięta; pusty katalog przyjęty (0) |
| `test_des_vcs_087_failed_coverage_json_is_a_measurement_failure` | atrapa: `coverage json` zapisuje pełny raport, ale kończy się kodem 1 | 4; `raport.md` z opisem awarii i odesłaniem do `coverage-json.log`, bez sekcji luk |
| `test_des_vcs_087_missing_json_report_is_a_measurement_failure` | atrapa: `coverage json` z kodem 0 bez pliku | 4 (nie wyjątek); `raport.md` z opisem awarii |
| `test_des_vcs_087_unreadable_json_report_is_a_measurement_failure` (parametryzowany) | `coverage.json`: niepoprawny JSON; bez `files`; plik modułu bez `summary`; lista zamiast obiektu; `files` jako lista | 4 (nie wyjątek); `raport.md` z przyczyną: niepoprawny JSON, brak klucza, nieoczekiwana struktura |
| `test_des_vcs_087_pytest_command_and_environment` | atrapa uruchamiania | `coverage run --rcfile=pyproject.toml --data-file=<out>/.coverage -m pytest -p no:cacheprovider -q tests`, potem `coverage json … -o <out>/coverage.json`, `PYTHONPATH=src`, katalog roboczy kopii |
| `test_des_vcs_087_report_sections_are_complete_and_sorted` | GapReport z każdym rodzajem wyniku | `raport.md` z wersją, zakresem, czasem i wszystkimi sekcjami, posortowany |

**Krok F2.1 planu naprawczego — REQ-VCS-207, kontrola bez zapisu** (`tests/test_traceability.py`, DEC-VCS-145)

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_req_vcs_207_matrix_is_current` | prawdziwe repo | `docs/TRACE.md` równy bajt w bajt macierzy z bieżących źródeł; test niczego nie zapisuje |
| `test_req_vcs_207_stale_or_missing_matrix_fails_without_writing` (parametryzowany) | mały korpus: brak `TRACE.md`; nieaktualny `TRACE.md` | zgłoszenie `docs/TRACE.md: REQ-VCS-207: brak pliku` albo `… plik nieaktualny` z poleceniem `python tools/write_trace.py`; bajty i czas modyfikacji pliku (albo jego brak) bez zmian |
| `test_req_vcs_207_generator_writes_the_matrix_and_is_idempotent` | mały korpus; generator z `--root`, potem z katalogu pakietu bez `--root` | plik równy `trace_file.expected_matrix`, porównanie przechodzi; drugi przebieg nie zmienia bajtów ani czasu modyfikacji; wypisuje „zapisano”, potem „bez zmian” |
| `test_des_vcs_040_generator_rejects_invalid_root_with_exit_2` (parametryzowany) | `--root` pusty; `--root` nieistniejący | kod 2, nic nie zapisane |
| `test_des_vcs_082_verification_modules_import_neither_product_nor_coverage` | AST modułów, z nowym `trace_file` | brak zakazanych importów |

Dowód zachowania: plik zapisany generatorem jest bajt w bajt równy tekstowi, który na tych samych źródłach liczył dotychczasowy test z HEAD; próba mutacyjna porównania (zawsze zgodne; bez porównania treści) zabita przez test na małym korpusie.

**Poza pytest**, bo wymagają pełnej suity: pierwszy przebieg `tools/coverage_review.py` na kopii indeksu, który rozstrzyga dzisiejsze funkcje niewykonane (usunięcie, test albo wpis); pomiar narzutu względem zwykłego przebiegu (czas obu, ta sama wersja). Wynik z wersją, zakresem i logiem trafia do Punktu wznowienia, a raport do `docs/experiments/` przy zamknięciu etapu. Wykonane 2026-11-12: [raport końcowy](experiments/coverage-review-20261112/raport.md); testy dla funkcji niewykonanych w `tests/ui/test_direct_handlers.py` i `tests/ui/test_startup_adapters.py`, sprawdzone [próbą mutacyjną](experiments/coverage-review-20261112/mutanty.log).

**Mapa przejść cyklu życia luki**

| Przejście | Test |
|---|---|
| Wykryta (z odwołaniami / bez odwołań) | `test_t_vcs_02_referenced_unexecuted_function_is_an_unresolved_gap`, `test_t_vcs_02_unreferenced_unexecuted_function_is_a_dead_code_candidate` |
| Wykryta → Pokryta | `test_t_vcs_02_executed_function_without_entry_is_fine` |
| Wykryta → Usunięta | `test_des_vcs_086_removed_function_leaves_no_result` |
| Wykryta → Zarejestrowana | `test_t_vcs_02_registered_gap_does_not_block` |
| Wykryta → Brak w wymaganiach → Pokryta | poza automatem: decyzja użytkownika, potem zwykły przyrost TDD |
| Zarejestrowana → Nieaktualna | `test_t_vcs_02_entry_for_executed_function_is_stale`, `test_t_vcs_02_entry_for_missing_symbol_is_stale` |
| Nieaktualna → koniec | `test_req_vcs_210_register_is_well_formed` (prawdziwy rejestr bez wpisów nieistniejących symboli) |

**Etap 6 — WSPOLPRACA:** zmiana tylko dokumentu; sprawdzają ją REQ-VCS-209 (odsyłacze i kotwice) i kontrola TRACE.

**Fala 1 planu naprawczego — korpus z zasianymi błędami** (`tests/test_seeded_faults.py`, krok F1.3, PW-17)

Technika: test charakteryzujący z zasianymi błędami (*seeded faults*). Jeden mały sztuczny projekt (SPEC, DESIGN, scenariusze, dokumenty, testy, moduły, rejestr `POKRYCIE.md`, linie wykonane) buduje jeden budowniczy w dwóch wariantach: czystym i z błędami dopisanymi do tych samych plików. Każdy zasiany błąd uruchamia tylko swoją regułę, więc każda reguła ma zgłosić dokładnie swoje błędy, pełnym tekstem. REQ-VCS-207 nie ma błędu do zasiania, bo macierz tylko przedstawia korpus, który oceniają pozostałe reguły (decyzja agenta). Reguły już istniały, więc zamiast czerwonego przebiegu próba mutacyjna: każda reguła po kolei zwraca pusty wynik, a przypadek jej reguły musi oblać na asercji o treści zgłoszeń; 2026-11-12 zabitych 11 z 11 mutantów, bez porażek innych przypadków.

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_ver_vcs_014_seeded_corpus_trips_each_traceability_rule` (parametryzowany po regule REQ-VCS-200–206) | korpus z błędami: DEC zdefiniowane w SPEC i DESIGN; skrót z listą samych numerów i odwołanie do niezdefiniowanego DEC; REQ bez AT, VER i DES; AT bez tagu REQ, VER i DES bez powiązań; test bez ID i test z niezdefiniowanym ID; AT `@confirmed` bez testu; moduł bez linii `Trace:`, z pustą linią i z niezdefiniowanym ID | dokładnie zasiane zgłoszenia danej reguły, pełną treścią |
| `test_ver_vcs_026_seeded_corpus_trips_each_verification_rule` (parametryzowany po regule REQ-VCS-208–211) | ten sam korpus: testy na REQ ZASTĄPIONE, na DES WYCOFANE i na DES bez drogi do REQ; zepsuty odsyłacz, zepsuta kotwica, plik nieosiągalny; funkcja niewykonana z odwołaniem, bez odwołania i wpis rejestru z nieznaną kategorią; test bez wyroczni i test z pomocnikiem bez wyroczni | jak wyżej |
| `test_ver_vcs_014_clean_corpus_keeps_each_traceability_rule_silent`, `test_ver_vcs_026_clean_corpus_keeps_each_verification_rule_silent` | korpus czysty: te same pliki bez dopisanych błędów | brak zgłoszeń i ostrzeżeń; dowód, że zgłoszenia w korpusie z błędami nie są szumem |
| `test_ver_vcs_026_every_rule_has_seeded_faults` | lista reguł korpusu | każda reguła REQ-VCS-200–211 poza REQ-VCS-207 ma co najmniej jeden zasiany błąd |

**Fala 2 planu naprawczego — wynik przypięty do wersji** (kroki F2.2 i F2.3, DES-VCS-088, DEC-VCS-142, PW-01, PW-11)

Technika: atrapa procesu dla narzędzia przeglądu (atrapa zapisuje podsumowanie w `pytest.log`) i repozytoria tymczasowe odizolowane od konfiguracji gita użytkownika (fixture `repo`) dla polecenia sprawdzającego; klasy równoważności dla skrótu drzewa, podsumowania pytest i zakresu. Czerwony przebieg na szkieletach: narzędzie przyjmuje `--tree` bez sprawdzania i nie dopisuje pól, polecenie sprawdzające zwraca 0 bez wypisywania.

`tests/test_coverage_review.py` (F2.2):

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_des_vcs_088_report_pins_tree_tools_and_pytest_summary` (parametryzowany po kodach 0, 1, 3, 4) | atrapa: zaliczona; niezaliczona; z blokadą; awaria `coverage json` | `raport.md` z drzewem indeksu, wersją Pythona, pytest i coverage oraz podsumowaniem pytest i trailerem |
| `test_des_vcs_088_trailer_for_every_exit_code` (parametryzowany po kodach 0, 1, 3, 4) | jak wyżej, podsumowania z liczbą zaliczonych | `trailer.txt` = `Verified: coverage_review=<kod> tests=<n> tree=<skrót>` i znak nowej linii |
| `test_des_vcs_088_unreadable_pytest_summary_gives_question_mark` (parametryzowany) | `pytest.log` pusty; zakończony tracebackiem | kod 0 bez zmian, `tests=?` w trailerze, „nie odczytano” w raporcie |
| `test_des_vcs_088_pytest_summary_line` (parametryzowany) | podsumowania z `-q`, z ostrzeżeniami i czasem `(g:mm:ss)`, z obramowaniem `=`, z porażkami, bez `passed`, `no tests ran`; linia niebędąca podsumowaniem; pusty log | linia i liczba zaliczonych albo brak |
| `test_des_vcs_088_tree_must_be_an_object_name` (parametryzowany) | pusty; za krótki; 39, 41 i 63 znaki; wielkie litery; znak spoza `0-9a-f`; osobno 40 i 64 znaki | kod 2 bez procesów i bez `--out`; poprawne przyjęte (0) |
| `test_des_vcs_088_missing_tool_version_is_reported_not_raised` | `importlib.metadata` bez pakietu `coverage` | kod 0, w raporcie `coverage: brak` |

`tests/test_check_verified.py` (F2.3, repozytorium z pakietem `packages/vcs_lite`):

| Test | Wejście | Oczekiwany wynik |
|---|---|---|
| `test_des_vcs_088_check_accepts_commit_with_matching_trailer` | commit zmieniający `src/`, trailer z drzewem z `git write-tree` przed commitem i drugim trailerem obok | kod 0, nic na stdout |
| `test_des_vcs_088_check_reports_each_violation` (parametryzowany) | bez trailera; `coverage_review=3`; `tree` sprzed dodania pliku do indeksu; dwa trailery `Verified`; wartość w innej postaci | kod 1, dokładnie linia `<krótki sha>: DES-VCS-088: <opis>` |
| `test_des_vcs_088_check_skips_commits_outside_src_and_tests` | zakres: commit tylko w `docs/` bez trailera, commit w `tests/` z poprawnym trailerem, commit w `src/` bez trailera | zgłoszony tylko commit w `src/` |
| `test_des_vcs_088_check_takes_package_paths_from_option` | pakiet w `app/`, `--package app` | commit w `app/src/` bez trailera zgłoszony; bez `--package` pominięty |
| `test_des_vcs_088_check_rejects_invalid_invocation_with_exit_2` (parametryzowany) | brak `--range`; `HEAD`; `A...B`; `..B`; `A..`; nieznana wersja; `--repo` poza repozytorium | kod 2, pusty stdout, na stderr przyczyna (nie późniejszy błąd gita) |
| `test_des_vcs_088_check_leaves_repository_untouched` | repozytorium z naruszeniami | ścieżki, bajty i czasy modyfikacji plików `.git` bez zmian |

Poza pytest: polecenie sprawdzające na prawdziwym repozytorium, tylko do odczytu; przed wprowadzeniem trailerów zgłasza brak trailera w każdym commicie zmieniającym `src/` lub `tests/`, co jest stanem wyjściowym, nie błędem.

## Uruchamianie

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-028 | Punkt wejścia `vcs-lite = "vcs_lite.ui.main:main"` w `[project.scripts]`, jak w `packages/utils`. | REQ-VCS-103 |
| DES-VCS-029 | Uruchamianie: `uv run vcs-lite` w katalogu byte-brewery, w środowisku workspace (obecnie Python 3.12.11, Tk 8.6). Kod nie korzysta z funkcji dostępnych tylko w Tk 9. | REQ-VCS-103, DEC-VCS-025 |
| DES-VCS-041 | Przed pierwszym `tkinter.Tk()` punkt startowy ustawia `TCL_LIBRARY` i `TK_LIBRARY` na `lib/tcl8.6` i `lib/tk8.6` Pythona bazowego (`sys.base_prefix`), o ile użytkownik ich nie ustawił i katalogi istnieją. Bez tego Tk nie startuje w venv z Pythona uv (OBS-VCS-009). | REQ-VCS-103, DEC-VCS-025 |
| DES-VCS-061 | `tools/make_app.py [--dest /Applications]` (bez zależności, poza paczką `src`): `shape_icon(rgb, size)` wpisuje logo przeskalowane do 824 × 824 w zaokrąglony kwadrat o promieniu 185,4 na przezroczystym płótnie 1024 (wygładzone krawędzie, próbkowanie 4 × 4) i zwraca PNG RGBA; piksele logo czyta `sips` (BMP 24 bity). `.icns` z rozmiarów 16–1024 (`sips`, `iconutil`). `Info.plist` przez `plistlib`: `CFBundleName` i `CFBundleDisplayName` „vcs-lite”, `CFBundleIdentifier` `io.github.m1981.vcs-lite` (decyzja agenta: od repozytorium na GitHubie), `CFBundleExecutable` `vcs-lite`, `CFBundleIconFile` `vcs-lite.icns`, `CFBundlePackageType` `APPL`, `NSHighResolutionCapable`. Program `Contents/MacOS/vcs-lite` to skrypt `sh`: przejście do byte-brewery i `exec .venv/bin/python -m vcs_lite.ui.main "$@"`, stderr dopisywane do `~/Library/Logs/vcs-lite/vcs-lite.log` (decyzja agenta: błędy startu z Findera nie giną). Paczka powstaje w katalogu tymczasowym obok celu i zastępuje istniejącą `vcs-lite.app` tylko wtedy, gdy jej `CFBundleIdentifier` jest nasz; obcej paczki o tej nazwie nie rusza. Przy okazji zapisuje `src/vcs_lite/ui/icon.png` (256 × 256, ten sam kształt) dla DES-VCS-062. | REQ-VCS-104, DEC-VCS-110, DEC-VCS-111 |
| DES-VCS-062 | `ui/main.build` po utworzeniu okna ustawia `wm iconphoto` z `ui/icon.png` (256 px, żeby nie obciążać pamięci, REQ-VCS-100); brak pliku albo błąd Tk nie przerywa startu. | REQ-VCS-104, REQ-VCS-100, DEC-VCS-112 |
| DES-VCS-030 | Kod zgodny z Pythonem 3.10+, żeby nie zawężać `requires-python` całego workspace i nie zmieniać zależności pozostałych pakietów. | Ograniczenia wejściowe, DEC-VCS-025 |

## Testy

| ID | Decyzja | VER |
|---|---|---|
| DES-VCS-031 | Testy jednostkowe `core/` na tymczasowych repo tworzonych przez git CLI w `tmp_path`; push i pull na lokalnym repo bare jako `origin`. Każdy wiersz T-VCS-01 ma swój test. Nazwy testów według DEC-VCS-029. | VER-VCS-001–004, VER-VCS-009 |
| DES-VCS-032 | Scenariusze AT dotyczące przycisków, pól i grup są testowane na `AppModel`, bez Tk. Ręczna weryfikacja w Tk tylko dla układu okna. Zgodne z DEC-VCS-029. Atrapy w `tests/fakes.py`: `ManualWorker` (ten sam kontrakt co `Worker`, zadania uruchamiane jawnie przez `settle()`) i `FakeDiffTool` (zapisuje wywołania, może edytować prawą stronę). AT-VCS-015 korzysta z prawdziwego `Worker` i lokalnego serwera HTTP odpowiadającego 401. | VER-VCS-003, VER-VCS-005, VER-VCS-008, VER-VCS-010 |
| DES-VCS-033 | Nazwy testów zawierają ID scenariusza i wymagania, np. `test_at_vcs_010_req_vcs_009_commit_only_staged`. `ACCEPTANCE.feature` jest dokumentacją, a wykonują go zwykłe testy pytest, bez `pytest-bdd`. | DEC-VCS-029 |
| DES-VCS-034 | Skrypt pomiaru `tests/measure_footprint.py` (program i moduł testu). Bez parametrów buduje w katalogu tymczasowym środowisko z REQ-VCS-100: 3 repo, jedno z 300 zmianami, plik 2000 linii i historią 4000 commitów z gałęzią scalaną co 40 commitów (`git fast-import`, ułamek sekundy zamiast tysięcy wywołań `git commit`); wynik podaje liczbę commitów wczytanych w panelu historii; `GIT_CONFIG_GLOBAL=/dev/null`, stały autor, własny plik ustawień. Uruchamia vcs-lite jako osobny proces w nowej grupie procesów (`start_new_session`), tymi samymi funkcjami co `ui/main.py`. Porównanie otwarte przez wtyczkę `external_diff_tool` z atrapą czekającą na zakończenie (strona w przeglądarce kończy proces od razu, więc nie trzyma porównania otwartego). Proces potomny wypisuje linię JSON `ready`, gdy okno jest widoczne, porównanie otwarte, a odświeżenie zakończone; od tej chwili liczy się 5 s bezczynności, w których `footprint -j` zbiera próbki tylko dla PID vcs-lite (mierzony tylko proces vcs-lite, DEC-VCS-042); wynikiem jest maksimum. Czas odświeżenia repo z 300 zmianami: mediana 5 odświeżeń po odrzuceniu pierwszego, `perf_counter`. Każde oczekiwanie ma limit czasu; w `finally` SIGTERM, po 3 s SIGKILL do całej grupy. Wynik: jeden obiekt JSON (próbki pamięci, czasy, data, wersje Pythona, Tk, macOS i gita, commit). Skrypt nie ocenia; progi sprawdzają testy AT-VCS-016 (≤ 85 MiB) i REQ-VCS-102 (< 1 s), a komunikat porażki zawiera cały wynik. | REQ-VCS-100, REQ-VCS-102, VER-VCS-006, DEC-VCS-060, DEC-VCS-061, DEC-VCS-067 |
| DES-VCS-035 | Test REQ-VCS-101: licznik wywołań w `gitcli` i sprawdzenie, że przez 10 s bezczynności bez fokusu nie było żadnego. | REQ-VCS-101 |
| DES-VCS-047 | Dziennik wywołań gita: przy ustawionej zmiennej `VCS_LITE_GIT_LOG=<plik>` `GitCli.run` przed uruchomieniem gita dopisuje linię JSON `{"t": <time.monotonic()>, "pid": …, "cmd": "<podpolecenie gita>"}`, bez ścieżek i treści. Zapis przez `os.open(O_APPEND|O_CREAT|O_WRONLY)` jednym `os.write`, więc wątki się nie przeplatają. Bez zmiennej nie powstaje żaden plik. Proces potomny pomiaru zapisuje w dzienniku linię `ready`; test sprawdza brak wywołań gita między nią a końcem okna bezczynności. W kroku 13 `MANUAL-UI.md` agent uruchamia okno z tą zmienną i czyta dziennik. | REQ-VCS-101, DEC-VCS-063, DEC-VCS-067 |
| DES-VCS-040 | Program sprawdzający śledzenie powiązań: pakiet `tests/verification/` według DES-VCS-082 (`corpus` — wczytanie dokumentów, testów i modułów oraz składnia ID; `trace_graph` — relacje; `trace_rules` — reguły; `trace_matrix` — tekst macierzy; `trace_file` — oczekiwany tekst `TRACE.md` i porównanie z plikiem) oraz `tests/test_traceability.py` (jeden test na regułę i testy samego programu). Zakresy z półpauzą są rozwijane; definicją jest wiersz tabeli zaczynający się od ID, nagłówek zaczynający się od ID albo tag `@AT_VCS_nnn`. Decyzje i wymagania oznaczone WYCOFANE lub ZASTĄPIONE nie liczą się jako pokrycie. Przełącznik `TDD_STARTED` w `verification/trace_file.py` włącza oblewanie za brak testów AT (DEC-VCS-037); przed TDD brakujące testy AT są ostrzeżeniami w macierzy. Tekst `docs/TRACE.md` (macierz z ostrzeżeniami REQ-VCS-205 przed TDD i ostrzeżeniami dokumentów DES-VCS-085) liczy jedna funkcja `trace_file.expected_matrix(root)`, używana przez test i generator (DEC-VCS-145). Test `test_req_vcs_207_matrix_is_current` tylko porównuje plik z nią bajt w bajt (`trace_file.trace_mismatch`) i niczego nie zapisuje; brak pliku albo różnica daje zgłoszenie `docs/TRACE.md: REQ-VCS-207: brak pliku` albo `… plik nieaktualny` z poleceniem generatora. Generator `tools/write_trace.py [--root <packages/vcs_lite>]` (domyślnie bieżący katalog) jako jedyny zapisuje plik, tylko gdy się różni, więc drugi przebieg niczego nie zmienia; wypisuje `docs/TRACE.md: zapisano` albo `docs/TRACE.md: bez zmian`, kod 0; `--root` bez `docs/SPEC.md`, `docs/DESIGN.md` albo `docs/ACCEPTANCE.feature` to błąd wywołania z kodem 2, bez zapisu. Podział testów (REQ-VCS-212): `trace_graph.req_to_tests` zwraca dla REQ dwa zbiory, bezpośredni (ID testu to ten REQ albo AT z jego tagiem) i pośredni (każde inne ID, z którego `covered_reqs` prowadzi do REQ). Macierz ma kolumny „Testy bezpośrednie” i „Testy pośrednie” zamiast „Testy” oraz sekcję „Do przeglądu: REQ tylko z testami pośrednimi” przed „Ostrzeżenia”: wiersz `REQ | testy pośrednie`, REQ ZASTĄPIONE i WYCOFANE pominięte, „brak”, gdy lista jest pusta. Decyzja agenta 2026-11-15: sekcja informuje i nie oblewa, bo REQ z samymi testami pośrednimi bywa poprawnie sprawdzone (o tym rozstrzyga człowiek, PW-06). | REQ-VCS-200–207, REQ-VCS-212, DEC-VCS-036, DEC-VCS-037, DEC-VCS-145 |
| DES-VCS-081 | Kontrola weryfikacji w czterech zagadnieniach, każde z jednym powodem do zmiany: wczytanie korpusu, reguły (śledzenie ID, wyrocznia testów), spójność dokumentów, analiza luk pokrycia. Reguły i analiza to czyste funkcje; format raportu pokrycia zna jeden adapter; efekty uboczne tylko w `tools/coverage_review.py`; wyjątki dokumentów i rozstrzygnięcia luk w dokumentach, nie w kodzie. Szczegóły: [Kontrola weryfikacji](#kontrola-weryfikacji-req-vcs-208211), DES-VCS-082–087. | REQ-VCS-208–211, DEC-VCS-137–139 |

## Kolejność realizacji

1. Sprawdzanie śledzenia powiązań (REQ-VCS-200–207), DES-VCS-040.
2. `core/status.py` (czysta funkcja) z testami T-VCS-01 oraz `core/difftool.py` z adapterem testowym.
3. `core/gitcli.py` i `core/repo.py` z testami na tymczasowych repo, w tym push i pull.
4. `core/settings.py`, potem `app/model.py` i `app/worker.py` z testami AT na modelu.
5. `ui/` i ręczna weryfikacja w Tk.
6. Pomiar DES-VCS-034 i przejście DoD.

## Ryzyka

| Ryzyko | Skutek | Środek zaradczy |
|---|---|---|
| Przeglądarka przestanie pokazywać lokalne pliki z `file://` albo zmieni ich otwieranie. | Porównanie albo podgląd się nie otwiera. | Próba OBS-VCS-013; komunikat DES-VCS-039; wtyczka narzędzia zewnętrznego (DES-VCS-037). |
| Diff tylko w przeglądarce (DEC-VCS-102). | Bez przeglądarki nie ma podglądu zmian. | Komunikat DES-VCS-039; wtyczka narzędzia zewnętrznego (DES-VCS-037). |
| Tk 8.6 na macOS jest starszy niż Tk 9 (gorsza obsługa trybu ciemnego, starsze zachowanie widgetów). | Tryb ciemny poza v1 (DEC-VCS-028); inne różnice niezbadane. | Ręczna weryfikacja UI w Tk 8.6 w kroku 4 kolejności realizacji. |
| Hook `pre-commit` może działać długo albo czekać na wejście. | Operacja W TOKU przez dłuższy czas. | Limit czasu 30 s (DES-VCS-003) może być za krótki dla ciężkich hooków; do obserwacji w użyciu. |
| Wiele tysięcy plików nieśledzonych, np. niezignorowany `node_modules/`. | Długi status i duża lista. | Do obserwacji; v1 nie ogranicza listy. |

## Pytania projektowe

Rozstrzygnięte: Q-VCS-012b, 012c, 015–019, 024–028. Q-VCS-029 rozstrzygnięte (DEC-VCS-044). Brak otwartych pytań projektowych.

Lista commitów pokazuje po prawej sumy linii dla każdego commita. `GitLog.commit_totals` odczytuje je zbiorczo jednym procesem na stronę, w wątku historii; przy błędzie pokazuje brak danych.

| ID | Decyzja | REQ |
|---|---|---|
| DES-VCS-080 | NoteStore identyfikuje repo skrótem SHA-256 jego pełnej ścieżki. Zapis UTF-8 przez plik tymczasowy i os.replace. NotesPanel przechowuje niezapisane szkice i stan edycji per repo, timer tylko po edycji; nie zapisuje po błędzie odczytu. Zamknięcie blokowane przy błędzie zapisu. Górny PanedWindow reguluje szerokość notatnika i dolnego panelu szczegółów. | REQ-VCS-046, DEC-VCS-133 |
