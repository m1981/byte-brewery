# Próba zmiany SDLC — rejestr i punkt wznowienia

Data: 2026-10-28. Status: **P0 ukończone; P1 w toku — kontrakt zapisany przed kodem**.

## Zamiar i upoważnienie

Użytkownik: „Ten projekt przebiegal sprawnie ale zrob sobie branch i dokonuj dowlnych zmian. Zapiusuj rejestra zmian do pliku zeby przetrwal kompatkowniae sesji”. Wskazany projekt: `/Users/michal/PycharmProjects/byte-brewery/packages/vcs_lite`.

Celem jest praktyczne sprawdzenie trudnej zmiany istniejącego programu i utrzymania kontekstu współpracy operator–agent. Ogólne założenia i DoD: `/Users/michal/PycharmProjects/iso-model-state/docs/PROBA-ZMIANY-ARCHIWIZACJA.md`. Niniejszy plik jest drugim prowadzonym dokumentem próby: rejestrem, docelowo także raportem. Nie jest kontynuacją osobnego `PRZEGLAD-SDLC-PILOTAZ.md`, który bada historyczne przyrosty. Nie zmienia jego wyników ani rejestru `PIL-*`.

Zgoda pozwala wykonywać lokalne zmiany eksperymentalne na gałęzi. Nie oznacza odbioru, zgody na push, wdrożenie ani modyfikowanie osobistych ustawień i repozytoriów użytkownika.

## Izolacja i odtworzenie

- Repozytorium: monorepo `byte-brewery`; vcs_lite nie ma osobnego repo Git.
- Baza: `c316fb77fe686dee8ecee0849ca1eef2be451843`.
- Gałąź produktu: `trial/archive-change`.
- Worktree: `/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial`.
- Oryginalny checkout pozostaje na `main`. Przy odczycie miał staged `.gitignore` oraz unstaged `packages/vcs_lite/docs/PROMPT-STARTOWY.md` i `packages/vcs_lite/docs/PRZEGLAD-SDLC-PILOTAZ.md`. Nie przeniesiono tych zmian; oryginalny checkout jest używany równolegle.
- Interpreter bez instalowania zależności: `/Users/michal/PycharmProjects/byte-brewery/.venv/bin/python`, Python 3.12.11. Import `vcs_lite.core.settings` sprawdzony: pochodzi z worktree.
- Dowody lokalne: `/Users/michal/PycharmProjects/iso-model-state/artifacts/archive-trial/p0/`. Katalog ignorowany przez repo procesu. Zachowane dowody: [evidence/archive-trial](evidence/archive-trial/manifest.json); manifest identyfikuje kod i testy przez SHA-256.
- Każde uruchomienie aplikacji musi podać `--settings` wskazujące plik w fixture. Nigdy nie uruchamiać eksperymentalnego kodu na domyślnym `~/Library/Application Support/vcs-lite/settings.json`.

Z katalogu worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python -m pytest -p no:cacheprovider -q packages/vcs_lite/tests
```

Nie używać `uv run vcs-lite` do próby: instalacja edytowalna wskazuje oryginalny checkout. Dla ręcznego demo użyć `PYTHONPATH=packages/vcs_lite/src` i jawnego `--settings`.

## Rzeczywisty kontrakt i lista wpływu przed kodem

| Miejsce | Obecne zachowanie | Znaczenie dla próby |
|---|---|---|
| SPEC, DEC-VCS-058 / REQ-VCS-018 | Nieobecne repo pozostaje widoczne, dopóki użytkownik go nie odznaczy. | Archiwizacja zmieniałaby regułę zapominania obserwowanego wpisu. |
| `ui/settings_dialog.py`, `RepoDialog.save` | Przekazuje pełną listę zaznaczonych nazw do modelu. | Jedyne znalezione produkcyjne wejście zmiany wyboru. Nie nazywać tego kasowaniem repozytorium. |
| `app/model.py`, `set_repos` / `repo_choices` | Zastępuje tuple nazw, usuwa niezaznaczone widoki, odświeża nowe; ponowny skan znajduje obecne repo. | Nieobecny, odznaczony wpis znika również z kolejnego wyboru; obecne repo można ponownie zaznaczyć. |
| `core/settings.py`, DES-VCS-019 | Jeden JSON, atomowe zastąpienie pliku; brak wersji schematu, locka między procesami i dziennika komend. | Atomowe zastąpienie nie chroni przed nadpisaniem przez drugi stary proces. Migracja/rollback wymagają jawnego kontraktu. |
| `ui/notes.py`, DES-VCS-080 / REQ-VCS-046 | Notatki w osobnych plikach identyfikowanych skrótem pełnej ścieżki. | Odznaczenie repo nie usuwa notatki. Archiwizacja wpisu nie jest ratowaniem utraconej treści notatek. |
| `tests/ui/test_settings_dialog.py`, `tests/app/test_model.py`, `tests/core/test_settings.py` | Testy wyboru, zapisu, niedostępnego repo i ponownego uruchomienia. | Bazowa regresja i przyszłe testy zmienionej reguły; dotychczasowe kryteria zachować jako historyczne. |

**Luka dopasowania:** pierwotny plan mówi o trwałym usuwaniu zadania. Produkt nie posiada takiej operacji. Najbliższy prawdziwy przypadek to „zapomnienie obserwowanego wpisu → archiwum wpisów i przywrócenie”, szczególnie dla repo niedostępnego na dysku. To zmiana trwałej konfiguracji obserwacji, nie danych Git. Brak wieloużytkownikowych uprawnień i workerów kasujących zadania nie może otrzymać fikcyjnego wyniku pass w ARC-01–09. Usuwanie plików tymczasowych stron nie jest sensownym zastępstwem: ich celowy krótki cykl życia jest odmiennym wymaganiem.

## Rejestr zmian

| ID | Wykonanie / decyzja | Weryfikacja i wynik |
|---|---|---|
| ARC-Z01 | 2026-10-28, A: utworzono osobny worktree i gałąź z bazowego commita. | `git worktree add -b trial/archive-change … c316fb77…` zakończone kodem 0; oryginalny indeks nie używany. |
| ARC-Z02 | A: rozpoznano rzeczywistą funkcję i zależne reguły; osobny rejestr zamiast dopisywania do historycznego audytu PIL. | Odczyt kodu i dokumentów, lista wpływu powyżej. Brak zmian implementacji. |
| ARC-Z03 | A: próba pełnej regresji w sandboxie. | `pytest.log`: exit 134, abort przy tworzeniu Tk; wcześniej sygnały F/E bez końcowego raportu. Wynik nie jest pass ani dowodem błędu archiwizacji. |
| ARC-Z04 | A: powtórzenie regresji z dostępem do sesji graficznej, bez zmiany kodu i zależności. | Exit 0: **693 passed w 83,37 s**, pełny log w `evidence/archive-trial/pytest-desktop.log`. Nie zmieniono źródeł ani testów produktu. |
| ARC-Z05 | A: odtwarzalna charakterystyka istniejącego modelu i magazynu. | `probe_baseline.py` zakończony kodem 0: wpis znika, notatka zostaje; nieznane pole znika po roundtrip; kontrolowany błąd zapisu pozostawia rozbieżność pamięci modelu. Dane wyłącznie tymczasowe. |
| ARC-Z06 | Niezależny R `archive_trial_scope_review`: odczyt kontraktu, wejść i ryzyk przed kodem. A przyjmuje jawne dopasowanie do wpisu obserwowania w ramach swobody udzielonej przez U. | R uznał bazę za odpowiednią wyłącznie dla zawężonej próby. Ustalenia i ich los poniżej. Nie jest to odbiór ani recenzja nieistniejącej implementacji. |
| ARC-Z07 | A: sprawdzenie osobnej kopii dokładnego indeksu przed commitem P0. | 22 testy traceability passed; odtworzono identyczne obserwacje P0; SHA-256 wszystkich źródeł i testów identyczne z pełną regresją 693 testów. Kod nie zmienił się, więc pełnej regresji nie powtarzano. Log: `evidence/archive-trial/index-traceability.log`. |

## Rozstrzygnięcie dopasowania i ustalenia R

**Decyzja agenta ARC-DA06, 2026-10-28:** badanym obiektem będzie wpis obserwowanego repo identyfikowany pełną ścieżką, także nieobecnego na dysku. Zastępujemy zapominanie wpisu archiwizacją/przywróceniem; nie kasujemy katalogów Git ani notatek. Powód: to rzeczywista funkcja produktu; wprowadzanie sztucznego modułu zadań pod gotowy scenariusz fałszowałoby próbę. Podstawą lokalnej zmiany jest zgoda U cytowana powyżej; nie jest to nowa zaakceptowana reguła dla głównej wersji vcs_lite.

- DEC-VCS-058 będzie jawnie zastąpione w zakresie usunięcia wpisu; stare wejście po granicy ma odmawiać. UI nowej operacji ma mówić o archiwizacji. Obecne kryteria i testy pozostają bazą P0, nie są teraz usuwane.
- Wszystkie zapisy ustawień (również motyw, widok i wysokość historii) muszą zachować nowe dane. Sam zapis atomowy jest niewystarczający wobec kilku instancji: P1 musi zapewnić wyłączność wspólnego zapisu albo kontrolę generacji z synchronizacją.
- B0 ignoruje nieznane pola: wykazane odtwarzalną próbą na hipotetycznym polu. B0 nie będzie bezpiecznym rollbackiem po migracji; potrzebna rzeczywista zachowana B1 i procedura odrzucająca B0.
- R wskazał rozbieżność pamięci po błędzie zapisu; potwierdzono ją kontrolowaną awarią. P1 musi zmieniać pamięć dopiero po skutecznym zapisie. Osobne podejrzenie R: callback operacji Git po usunięciu obserwowanego wpisu może zgłosić KeyError. To **niepotwierdzone**, wymaga testu z kontrolowanym harmonogramem.
- Osobne pliki ustawień mogą reprezentować kohorty konfiguracji, lecz aplikacja nie ma wieloużytkownikowej autoryzacji. Nie będziemy raportować zaliczenia prób obcego użytkownika. Nowe kryteria muszą być wyraźnie oznaczone jako adaptacja, z zachowaniem pierwotnego planu.
- Migracja dotyczy wpisów obserwowania; notatki pozostają osobnym magazynem. Test restore ma potwierdzić zachowanie ich treści. Nie odtwarzamy nazw zapomnianych przed granicą.

## Kontrakt P1 przed kodem

2026-10-29, polecenie U: „wykoanj Dalej rzetelnie”. Wykonujemy REQ-VCS-047–049 / DES-VCS-081–083 / AT-VCS-071–074. Granica przyrostu: działająca B1 i jej dowody; bez P2–P4, backfillu, poleceń archive/restore ani aktywacji na danych osobistych. Makieta nowych kontrolek należy do P2, bo w P1 dostępne są tylko dotychczasowe kontrolki i komunikaty odmowy; korekta wcześniejszego przypisania makiety do P1 (decyzja agenta ARC-DA08).

| Próba | Wejście / oczekiwanie zapisane przed implementacją |
|---|---|
| P1-01 | Legacy repos=[alpha]; load nie zmienia bajtów, save motywu daje schemat 2 i zachowuje wybór. |
| P1-02 | Schemat 2, active alpha, archived /root/ghost, retired=true, enabled=false, dodatkowe migration/receipts; każda preferencja i restart zachowują archiwum/metadane, ghost poza aktywnymi. |
| P1-03 | Schemat 3, bool zamiast numeru, zły typ flagi, względna/powtórzona ścieżka, aktywne w archiwum, archiwum bez polityki: jawna odmowa bez nadpisania pliku. |
| P1-04 | Dwa niezależne odczyty i dwa procesy: pierwszy zapis skuteczny; drugi z tą samą rewizją odmawia. Zajęta blokada daje szybką odmowę. Badamy te konkretne harmonogramy, nie wszystkie możliwe przeploty; także pierwszy zapis nieistniejącego pliku i ponowienie po odczycie. Odmowa zajętości w lokalnym teście ma wrócić w czasie poniżej 1 s. |
| P1-05 | Wstrzyknięty błąd os.replace: stare bajty, rewizja i dane modelu bez zmian; plik tymczasowy posprzątany; poprawione ponowienie może przejść. |
| P1-06 | Stary wybór usuwa ghost przed granicą; po activate_archive_policy odmawia. Także żądanie z odczytem sprzed aktywacji i po rzeczywistym disable_archive_exposure(expected) na fixture z enabled=true; żadne usunięcie nie dochodzi do zapisu. |
| P1-07 | Próby wyczyszczenia archiwum, zmiany rootdir po polityce, cofnięcia retired lub usunięcia dodatkowych metadanych zwykłym save: odmowa. |
| P1-08 | set_repos i wszystkie trzy preferencje przy błędzie zachowują pamięć; UI pokazuje błąd, dialog nie zamyka się, wybory kontrolek odpowiadają modelowi. |
| P1-09 | Sterowany callback operacji Git po wyłączeniu repo oraz po ponownym dodaniu tej samej nazwy: brak KeyError, brak odświeżenia nowego RepoView i brak dalszej operacji on_success. |
| P1-10 | Zapis pliku fixture przez niezależnego producenta schematu 2; B1 czyta i zapisuje preferencje bez utraty danych. Procedura odrzuca B0, zachowuje B1 jako rzeczywisty commit. To nie dowód P2, który jeszcze nie istnieje. |

**DoD P1:** wszystkie powyższe przypadki wykonane, istotne RED z asercji zachowania, regresja produktu, kontrola czułości (pominięcie CAS, strażnika, zachowania danych i kolejności zapisu), niezależny przegląd bez otwartych uwag blokujących, commit B1 i instrukcja użycia/rollbacku. Odbiór całej próby pozostaje po P4. Miary kosztu U z planu głównego nadal nieustalone — P1 nie deklaruje ich spełnienia.

**Granica ochrony:** współpracujące instancje B1 na lokalnym systemie plików macOS. Przed pierwszym zapisem schematu 2 (także zwykłej preferencji, jeszcze bez aktywacji polityki) zakończyć wszystkie B0 i nie uruchamiać ich na nowym pliku; flock nie zatrzyma B0 ani ręcznego edytora ignorującego blokadę. Nie obiecujemy odporności na utratę zasilania, współdzielony sieciowy system plików ani naprawy historycznie zapomnianych wpisów.

## Punkt wznowienia

**Wykonano:** P0, niezależne dopasowanie i charakterystykę bazowej operacji; 693/693 testy. **Nie wykonano:** P1–P4, migracji, flag, archiwizacji w UI, kontroli czułości, pomiaru użytkowego ani odbioru.

**Następny przyrost / A — P1:** zapisać REQ/DES/AT i konkretne wyrocznie dla wpisów obserwowania, przygotować makietę jasno nazwanych archive/restore, następnie TDD wydania zgodności B1: format danych, wspólny zapis, obsługa błędu, ochrona metadanych przez każdy zapis i strażnik starego wejścia. Zachować B1 jako rzeczywisty punkt rollbacku przed P2. P2: kontrolowana ekspozycja i migracja z przerwaniem/ponowieniem; P3/P4: pełne przełączenie, usunięcie przejściowego kodu i ponowna ocena. Zakres technicznego DoD musi zostać dopasowany **przed** kodem, bez wpisywania pass za przypadki nieobecne w aplikacji.

**Otwarte / A:** potwierdzić zachowanie callbacka Git po wyłączeniu repo; ustalić współdzieloną granicę zapisu i wyrocznie P1. **R:** kolejny przegląd konkretnego kontraktu oraz końcowej implementacji, nie powtórny odczyt P0. **U:** ocena użyteczności i odbiór konkretnego wyniku na końcu; nie przypisano domyślnego zatwierdzenia. Pełny DoD próby pozostaje niespełniony.


2026-10-29 / ARC-Z09: zapisano kontrakt i wyrocznie P1 przed kodem; źródło zgody powyżej. Następny krok A: niezależny R, commit specyfikacji, testy RED.

2026-10-29 / ARC-Z10: niezależny R `p1_contract_review` wskazał zbyt późną granicę B0 i niejednoznaczności formatu/awarii. Poprawiono przed implementacją: zakaz B0 od pierwszego zapisu schematu 2, pola wymagane i normalizacja w DES-VCS-081, wyłączenie ekspozycji osobną metodą, atomowy punkt zatwierdzenia i skończone harmonogramy. RED początkowy: 36 failed, 1 passed; brak schematu, utrata danych, przyjęcie starych zapisów i zmiana pamięci są porażkami zachowania. Część testów nowego API upadła z powodu brakujących pól/metod — nie liczymy ich jako dowodu czułości. Log red.log zachowany.
