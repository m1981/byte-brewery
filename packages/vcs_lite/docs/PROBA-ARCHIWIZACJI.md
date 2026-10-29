# Próba zmiany SDLC — rejestr i punkt wznowienia

Zaktualizowano: 2026-10-29. Status: **P0–P4 wykonane technicznie; niezależny R P4 bez blokerów. Wynik całej próby częściowy wobec pełnego DoD; ocena użyteczności/kosztu i odbiór U otwarte.**

**Bieżący punkt wznowienia:** „Domknięcie P4 i wynik całej próby” na końcu tego pliku. Kod/testy P4: 7e2c1fd, 800 testów dokładnego indeksu passed; finalny tag trial-archive-p4 obejmuje zapis R i korektę ewidencji. P0–P3 zachowane w historii/tagach. Historyczne „następne kroki” poniżej nie zastępują tego punktu. Kolejne działanie to ocena wyniku i powrót do pozostałego E3, bez P5 ani nowej fazy naprawczej.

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

## Punkt wznowienia po P0 — historyczny

**Wykonano:** P0, niezależne dopasowanie i charakterystykę bazowej operacji; 693/693 testy. **Nie wykonano:** P1–P4, migracji, flag, archiwizacji w UI, kontroli czułości, pomiaru użytkowego ani odbioru.

**Następny przyrost / A — P1:** zapisać REQ/DES/AT i konkretne wyrocznie dla wpisów obserwowania, przygotować makietę jasno nazwanych archive/restore, następnie TDD wydania zgodności B1: format danych, wspólny zapis, obsługa błędu, ochrona metadanych przez każdy zapis i strażnik starego wejścia. Zachować B1 jako rzeczywisty punkt rollbacku przed P2. P2: kontrolowana ekspozycja i migracja z przerwaniem/ponowieniem; P3/P4: pełne przełączenie, usunięcie przejściowego kodu i ponowna ocena. Zakres technicznego DoD musi zostać dopasowany **przed** kodem, bez wpisywania pass za przypadki nieobecne w aplikacji.

**Otwarte / A:** potwierdzić zachowanie callbacka Git po wyłączeniu repo; ustalić współdzieloną granicę zapisu i wyrocznie P1. **R:** kolejny przegląd konkretnego kontraktu oraz końcowej implementacji, nie powtórny odczyt P0. **U:** ocena użyteczności i odbiór konkretnego wyniku na końcu; nie przypisano domyślnego zatwierdzenia. Pełny DoD próby pozostaje niespełniony.


2026-10-29 / ARC-Z09: zapisano kontrakt i wyrocznie P1 przed kodem; źródło zgody powyżej. Następny krok A: niezależny R, commit specyfikacji, testy RED.

2026-10-29 / ARC-Z10: niezależny R `p1_contract_review` wskazał zbyt późną granicę B0 i niejednoznaczności formatu/awarii. Poprawiono przed implementacją: zakaz B0 od pierwszego zapisu schematu 2, pola wymagane i normalizacja w DES-VCS-081, wyłączenie ekspozycji osobną metodą, atomowy punkt zatwierdzenia i skończone harmonogramy. RED początkowy: 36 failed, 1 passed; brak schematu, utrata danych, przyjęcie starych zapisów i zmiana pamięci są porażkami zachowania. Część testów nowego API upadła z powodu brakujących pól/metod — nie liczymy ich jako dowodu czułości. Log red.log zachowany.


2026-10-29 / ARC-Z11: implementacja B1 po specyfikacji 80bcd1e. SettingsStore: schemat 2, CAS i flock, zachowanie metadanych, osobna aktywacja i wyłączenie ekspozycji; model po skutecznym zapisie, tożsamość callbacków, komunikaty UI. Pierwsze GREEN: 61 passed i 1 niezgodny stary test zapisujący bez odczytu; poprawiono przygotowanie tego testu do nowego kontraktu, zachowując jego sprawdzenia. Drugi istniejący test odmowy I/O otrzymał świeżą migawkę, aby nie przechodził z powodu CAS. 98 testów celowanych passed. R wskazał checkbox po odmowie: osobny RED 1 failed/3 passed, poprawiono reset wyboru. Dodano drugi proces także dla nieistniejącego pliku i retry. Cztery mutanty rzeczywistych naruszeń wykryte asercjami w kopiach; kod dostawy bez mutantów.

2026-10-29 / ARC-Z12: niezależny producent fixture schematu 2 i check_release.py. B0 odrzucony z powodu utraty pól i przyjęcia usunięcia; B1 kompatybilny. Pierwsza próba B1 ujawniła źle przygotowane ścieżki fixture (/var zamiast znormalizowanego /private/var); odmowa była poprawna, zachowano b1-invalid-fixture.json, następnie poprawiono producenta i powtórzono. To nie wynik migracji P2. Pełna regresja oraz domknięcie R jeszcze do wykonania.

## Uruchomienie B1 i granica rollbacku

1. Używać wyłącznie testowej kopii ustawień. Zakończyć wszystkie B0 **przed pierwszym zapisem B1**, także zmianą motywu. Zachować kopię starych ustawień do porównania; jej przywrócenie później mogłoby utracić nowe dane, więc nie jest automatyczną procedurą rollbacku.
2. B1 identyfikuje lokalny tag `trial-archive-b1`, tworzony po commicie zweryfikowanej dostawy. W P2 kandydatem rollbacku jest kod z tego tagu i bieżące dane, nie kod B0 ani stary backup. Sprawdzić tag/commit i hashe według manifestu P1, a następnie uruchomić kontrolę na kopii danych. Jeśli P2 zmieni schemat/znaczenie pól, zgodność B1 trzeba sprawdzić ponownie.
3. Z katalogu monorepo kontrola wydania: `PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python packages/vcs_lite/docs/evidence/archive-trial/p1/check_release.py`. Kod 0 oznacza przejście dokładnie tej próby zgodności, 1 — kandydata odrzuconego, 2 — błąd wykonania. Brak poprawnego wyniku zatrzymuje procedurę. Wynik B0=1 zapisano w b0-rejected.json; B1=0 w b1-compatibility.json. Skrypt zawsze pracuje w TemporaryDirectory i nie dotyka pliku użytkownika.
4. Testowe uruchomienie UI: `PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python -m vcs_lite.ui.main --settings <testowy-plik.json>`. Nie używać domyślnego pliku ustawień. P1 nie dodaje przycisków archiwizacji; po polityce stary dialog może tylko odmówić zapominania/przywracania.
5. Wyłączenie ekspozycji wykonuje `store.disable_archive_exposure(store.load())` na testowym pliku. Zachowuje dane i delete_retired; przed powrotem do B1 wykonać je kontrolowanym krokiem z dowodem. B1 samo nie usuwa nowych danych ani nie przywraca starej polityki. Nowe polecenia archiwizacji nie są dostępne w B1.
6. Po konflikcie zapisu aplikacja zachowuje swój stan i pokazuje instrukcję ponownego odczytu przez restart. Zakończyć pracę z notatkami przez zwykłe zamknięcie (istniejąca ochrona błędów zapisu notatek), ponownie otworzyć testowe ustawienia i świadomie powtórzyć zamiar. Nie nadpisywać pliku starym obiektem Settings.

**Punkt wznowienia na czas wykonania P1:** A kończy pełną regresję na kopii indeksu, niezależny R rozlicza poprawki; potem manifest, commit i tag B1. Dopiero po tej dostawie następnym przyrostem będzie P2. N1–N3/E3 i odbiór całej próby nadal otwarte.


## Wynik P1 i aktualny punkt wznowienia — 2026-10-29

**ARC-Z13 / A:** pełna regresja dokładnej kopii indeksu: **746 passed w 82,77 s**, bez skip i bez błędów. To 693 wcześniejsze przypadki i 53 nowe; nie każdy nowy przypadek ma odrębny zachowaniowy RED (szczegóły w R). Źródła, testy i pyproject.toml dostawy porównano bajtowo przez SHA-256 z kopią indeksu. Osiem hashy kodu/testów wskazanych przez R zgodne. [Manifest](evidence/archive-trial/p1/manifest.json), [pełny log](evidence/archive-trial/p1/full-index.log), [przegląd R z aneksem instrukcji](evidence/archive-trial/p1/implementation-review.md). Surowe logi pytest zachowują oryginalne końcowe spacje; kontrola diff dla kodu i dokumentów (poza surowymi .log) przechodzi.

| Kryterium P1 | Wykonany dowód |
|---|---|
| P1-01–03: legacy, ochrona danych, walidacja | AT-VCS-071 i parametryzowane testy REQ-VCS-047; pełna regresja. |
| P1-04: procesy, aktualność, brak pliku, retry | REQ-VCS-048: subprocess existing=True/False, zajęty flock <1 s, ponowny odczyt, zmiana samych bajtów. |
| P1-05: awaria przed zatwierdzeniem | Wstrzyknięty błąd replace z zachowaniem bajtów i sprzątaniem; dodatkowe próby R fsync oraz cleanup po commit. |
| P1-06–07: polityka i metadane | AT-VCS-073; rzeczywista aktywacja i wyłączenie ekspozycji; odmowy starych żądań i zmian chronionych danych. |
| P1-08–09: model, UI, callbacki | AT-VCS-074 i testy UI; RED R-01, odtworzenie kontrolek, tożsamość RepoView, brak dalszego on_success i odświeżenia nowego widoku. |
| P1-10: wersja zgodności | Niezależny fixture, B0 rejected / B1 compatible, manifest materiału i lokalny tag trial-archive-b1; instrukcja powyżej. |
| Czułość / niezależność | Cztery mutanty ubite asercją albo DID NOT RAISE; R-01 i R-02 zamknięte, niezależne 49 testów core/app, bez otwartych blokerów. |

**Wynik:** DoD technicznego przyrostu P1 spełniony w zadeklarowanych granicach; nie jest to odbiór całej próby. Nie wykonano archive/restore, backfillu, pomiaru użyteczności, oceny kosztu U ani ręcznej oceny wyglądu przez użytkownika. P1-10 sprawdza niezależny fixture, nie dane z przyszłego P2. Nie zmieniano modelu procesu v0.7 ani osobistych ustawień.

**Następny krok / A: P2.** Wprowadzić jawne operacje archiwizacji/przywracania i makietę ich UI, przed kodem określić idempotencję oraz postęp migracji, następnie wykonać ograniczoną ekspozycję, przerwanie/wznowienie i ponowienia przez TDD. Zachować B1; każdą zgodność P2→B1 sprawdzić na danych rzeczywiście zapisanych przez P2. **R:** ocenić nowy kontrakt P2 i jego wynik. **U:** przed pomiarem całej próby ustalić proponowane progi kosztu, na końcu ocenić użyteczność i odebrać konkretny wynik. Nie żądać ponownie zgody na już autoryzowaną lokalną próbę.


## Kontrakt P2 przed kodem — 2026-10-29

**ARC-Z14 / zamiar U:** „wykonaj P2 i pamietaj o celu glownym”. P2 jest jednym sprawdzianem trudnej zmiany dla współpracy operator–agent. Nie budujemy silnika procesu ani uniwersalnego systemu migracji. Specyfikacja: DEC-VCS-136, REQ-VCS-050–053, DES-VCS-084–086, AT-VCS-075–078. Baza B1: 5dafd1e / trial-archive-b1. Odczyt zegara przygotowania: 2026-10-29 19:57:40 UTC (czas ścienny, nie pomiar aktywnej pracy U).

**ARC-DA09:** katalog migracji zawiera tożsamość/nazwę, bez drugiej kopii active/archived, ponieważ B1 ma już autorytatywne listy. Adaptacja pierwotnego backfillu stanu z planu jest jawna: sprawdzamy rzeczywiste wznowienie rozszerzenia danych, a ochronę nowszej archiwizacji mierzymy na istniejących listach. **ARC-DA10:** powtórny receipt może być odczytany z flagą off; odczyt nie zmienia danych. Nowe polecenie przy off zawsze odmawia. Zakres ID to dany plik ustawień; nie jest to system wieloużytkownikowych uprawnień.

| Wyrocznia | Przebieg i oczekiwany wynik przed kodem |
|---|---|
| P2-01 | alpha, beta i brakujące ghost: prepare zachowuje listę, atomowo retired=true i kolejkę, enabled=false; pilot enable=true, kontrola off. Nieprzygotowany/brak konfiguracji/malformed/obcy path odmawia. Retarget symlinka wpisu oraz osobno rootdir po prepare: odmowa bez zmiany JSON/notatki. |
| P2-02 | Archive(alpha,A) → restart → Restore(alpha,B): zachowane pełna ścieżka/nazwa i bajty notatki; zwykła lista i archiwum rozłączne; ghost można przywrócić mimo braku na dysku. |
| P2-03 | Commit A, utracone potwierdzenie → retry starego expected/A: jeden skutek i jeden receipt, brak nowego generation. Restore B → retry A: stan active, historyczny wynik archived. Inny payload przy A odmawia bez zmiany bajtów. |
| P2-04 | migrate_batch(1) → przerwanie procesu → archiwizacja przez drugi proces → stale batch odmawia → reload i wznowienie. Brak utraty/nadpisania archive; ponowienie zakończonej migracji bez nowego zapisu. |
| P2-05 | Błąd przed replace komendy/partii: brak połowicznego receipt, skutku i postępu; po poprawce można powtórzyć. Dwa procesy z tym samym ID: zajęta blokada może odmówić (LOCK_NB); po zwolnieniu retry odczytuje historyczny wynik, bez ponownego skutku. |
| P2-06 | UI: jawne akcje i listy, odmowa zachowuje stan; „Ponów” zachowuje ID, „Odśwież” czyta nową migawkę; po off nowe działania odmawiają. Stare set_repos i B1 nie omijają zakazu. |
| P2-07 | B1 z tagu na danych zapisanych przez P2: po off zmienia preferencję, zachowuje katalog/postęp/receipts i archiwum; powrót P2 nadal rozpoznaje receipt i stan. B0 pozostaje odrzucone. Po zakończonym backfillu rzeczywiste B1 dodaje nowy aktywny wpis: kolejna partia go kataloguje, zachowuje archive/receipts, a dalsze powtórzenie nic nie zapisuje. |
| P2-08 | Czułość: mutant powtórnego wykonania A cofa restore; mutant backfillu przywraca archiwum. Testy wykrywają oba asercją zachowania. |

**DoD P2:** wyrocznie powyżej, RED/GREEN, pełna regresja dokładnej dostawy, R bez otwartych blokerów, zachowane B1 i P2, działające izolowane demo oraz zapisany wpływ/ograniczenia dla głównego celu. Nowy UI można wykonać w ramach udzielonej swobody gałęzi; makieta jest decyzją agenta, nie fikcyjną akceptacją wizualną U. Ręczny odbiór wyglądu pozostaje czynnością U, nie warunkiem deklarowania wykonanego kodu/testów.

**Próba procesu w P2:** przed przekazaniem zachować oczekiwania do pięciu pytań w pliku dowodowym; nowy R otrzyma tylko repo i punkt wejścia, bez rozmowy. Sprawdzimy odtworzenie celu, wariantu, dowodu/blokady, zakresu zgody i następnego kroku. Wynik będzie obserwacją, nie akceptacją progów narzutu. Odnotować faktyczny zakres ręcznie utrzymywanych plików i błędy wykryte przez kontrole; nie wnioskować z liczby testów o oszczędności czasu U.

**Granica końca:** P2 pozostawia współistnienie kodu i flagę; P3/P4 oraz odbiór całej próby nie są wykonywane pod nazwą P2. Powstałe wnioski mają zasilić E3–E5; bez samoczynnej zmiany process.yaml.

**Historyczny punkt wznowienia przed kodem / A:** kontrakt i makieta, R, commit specyfikacji, TDD P2. Dotychczasowe sekcje wyniku P1 pozostają historią i dowodami.

2026-10-29 / ARC-Z15: R p2_contract_review przed kodem wskazał brak jawnych prób retarget aliasu/rootdir i dodania wpisu przez B1 po zakończonym backfillu. Wyrocznie uzupełniono. Ponowne prepare ze świeżą rewizją jest no-op (nie resetuje flagi, katalogu ani receipts); stara rewizja odmawia. Dwa procesy uwzględniają legalną odmowę zajętego locka i retry. To doprecyzowanie istniejących wymagań, bez rozszerzania P2.

2026-10-29 / ARC-Z16: specyfikacja P2 w commicie 14da4fb. RED API (brak modułu/metody) nie jest dowodem zachowania. Pierwsza implementacja bez obsługi replay: red-replay.log **3 failed / 25 passed**, ponieważ CAS odrzucał odczyt wykonanego polecenia. Dodano receipt przed CAS: core wraz ze starymi Settings **53 passed**. UI pierwsza integracja **96 passed / 1 failed**: test oczekiwał komunikatu off mimo wcześniejszej odmowy CAS. Zachowano log; poprawiono wyrocznię, aby sprawdzić odmowę stale, potem odświeżyć i sprawdzić off. Nie zmieniono kodu w celu ukrycia tej porażki. Niezależny przegląd implementacji rozpoczęty.

2026-10-29 / ARC-Z17: rzeczywisty moduł SettingsStore z B1 5dafd1e na danych zapisanych przez P2: kompatybilny, zachowuje częściowy postęp/receipt/archive, po zakończeniu backfillu dodaje nowy wpis, który P2 kataloguje bez reaktywacji archiwum. To test magazynu B1 w subprocess, nie całego GUI B1. Dwa mutanty (reexecute receipt, backfill reactivates) wykryte asercjami. Recenzent R wykrył R-P2-01 (pusty Projekt po adopcji preferencji z innej instancji) i R-P2-02 (wysokość historii). RED 2+1 porażki zachowania, poprawki i niezależna weryfikacja R: 78 core/app + 22 UI passed, brak otwartych blokerów. A po poprawkach: 59 testów P2/trace passed. Status @confirmed AT075–078 dotyczy kryteriów wykonywanej próby z upoważnienia U, nie odbioru etapu/wyglądu.

2026-10-29 / ARC-Z18: utworzono izolowane demo pilot/control (osobne pliki ustawień, wspólne wyłącznie testowe repo). Rzeczywiste composition root i okna uruchomione: pilot eksponuje archiwum, kontrola nie; przyciski mieszczą się w 560×380. Wyniki ui-smoke-*.json. Nie wykonywano subiektywnego odbioru wyglądu za U. Następny krok: pełna regresja kopii indeksu, przekazanie kontekstu, manifest i dostawa P2.

## Wynik techniczny P2 i użycie demo — 2026-10-29

**ARC-Z19:** pełna regresja dokładnego indeksu: **783 passed w 87,18 s**, bez skip. To 746 przypadków B1 i 37 nowych parametrów/przypadków P2. [Pełny log](evidence/archive-trial/p2/full-index.log), [R](evidence/archive-trial/p2/implementation-review.md), [B1 na rzeczywistych danych P2](evidence/archive-trial/p2/b1-actual-p2.json), [mutanty](evidence/archive-trial/p2/mutants.json). Część testów zaczęła od braku API, nie porażki zachowania; nie przypisujemy jej fikcyjnego RED. Istotne porażki zachowania: red-replay.log, red-review-project.log, red-review-height.log i oba mutanty.

| Kryterium P2 | Dowód i granica |
|---|---|
| P2-01 | Prepare/repeat/stale, off, brak konfiguracji, malformed, obcy wpis, retarget wpisu/root, duplikat aliasu — test_archive_commands.py. Nie chronimy przed zmianą symlinka dokładnie w trakcie transakcji przez zewnętrznego administratora. |
| P2-02 | Restart usługi, archive/restore alpha i nieobecnego ghost; rzeczywisty NoteStore w UI zachowuje bajty notatki. Pliki repo nie są kasowane. |
| P2-03 | Utrata potwierdzenia, konflikt ID/payload, A→B→retry A, brak nowego zapisu; UI pokazuje bieżącą listę i historyczne potwierdzenie oddzielnie. |
| P2-04 | Proces kończy się kodem 23 po pierwszej partii; drugi proces archiwizuje beta; stale batch odmawia; wznowienie nie przywraca beta. Zakończona migracja jest no-op. |
| P2-05 | Awaria przed replace dla przygotowania/partii/polecenia: brak częściowego zapisu; flock odmawia zajętości, retry po zwolnieniu odczytuje receipt. Badamy konkretne harmonogramy, nie wszystkie przeploty. |
| P2-06 | 8 prób nowego UI; retry z tym samym ID, nowy cel z nowym ID, reload, off w otwartym oknie, brak wejścia w kontroli; stare testy i niezależna recenzja integracji. |
| P2-07 | Rzeczywisty moduł B1 z niezmiennego commita: preferencja, odmowa forget, zachowanie metadanych; dodanie nowego wpisu po zakończeniu backfillu. To nie wykonanie całej aplikacji B1. |
| P2-08 | Dwa mutanty wykryte asercjami zachowania; kopie tymczasowe, kod dostawy bez mutantów. |

**Demo lokalne:** `/Users/michal/PycharmProjects/iso-model-state/artifacts/archive-trial/p2-demo/`. Fixture zawiera repo alpha/beta, nieobecny ghost, notatkę alpha oraz osobne pliki pilot/control. Migracja jest celowo częściowa; pilot ma beta w archiwum. Kopia danych i receipts pozostają testowe. Wygenerowanie świeżego demo (katalog musi nie istnieć) i uruchomienie z katalogu worktree:

```sh
PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python packages/vcs_lite/docs/evidence/archive-trial/p2/make_demo.py /tmp/vcs-p2-demo-new
PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python -m vcs_lite.ui.main --settings /tmp/vcs-p2-demo-new/pilot/settings.json
```

W oknie: **Repozytoria… → Archiwum… → wybierz alpha → Archiwizuj → wybierz alpha w archiwum → Przywróć**. Po ponownym wyborze alpha notatka pozostaje. Dla `control/settings.json` nie ma wejścia Archiwum, a stare zapominanie po granicy odmawia. Do ręcznej oceny: czy nazwy/listy, komunikat odmowy i „Ponów” wyjaśniają wynik bez odczytu kodu; nie oznaczono tego jako zaakceptowanego przez U.

„Ponów” zachowuje ID w pamięci otwartego dialogu. Zamknięcie dialogu lub aplikacji traci ten lokalny zamiar; trwałe receipts pozostają w JSON i można je odczytać usługą znając ID. Nie zbudowano trwałej kolejki poleceń UI ani automatycznego ponawiania po restarcie. „Odśwież” nie zastępuje pending nowym ID. Nowy cel/akcja tworzy nowe ID. Wyłączenie ekspozycji nie usuwa receipts ani nie cofa granicy polityki. W P2 receipts nie są przycinane; ich retencja i skala produkcyjna nie zostały sprawdzone.

**Rollback:** zastosować instrukcję B1 powyżej, najpierw zakończyć nowe operacje i wyłączyć ekspozycję na świeżej migawce, zachować bieżące dane; kandydatem jest wyłącznie zachowane B1. `check_b1.py` powtarza test na danych produkowanych od nowa przez P2, w TemporaryDirectory. Nie traktować dawnego backupu jako zachowującego późniejsze dane. B0 nadal niedopuszczalne. Nie wykonywano rollbacku ani migracji na danych użytkownika.

**Rozliczenie końca P2 / A:** wynik niezależnego odtworzenia kontekstu poniżej; manifest zgodności kodu/indeksu/recenzji w evidence/archive-trial/p2/manifest.json; dostawę utrwala lokalny tag trial-archive-p2. Techniczne sprawdzenia nie są odbiorem całej próby. **Następny przyrost po dostawie / A:** ograniczone P3/P4, potem ocena próby i powrót do pozostałego E3; bez kolejnego ogólnego frameworka. **U:** ocena użyteczności/wyglądu i uzgodnienie progów kosztu przed końcowym odbiorem; zgoda na P2 nie zastępuje tego odbioru.


## Wnioski dla celu głównego i punkt wznowienia po P2

**ARC-Z20 / próba przekazania kontekstu:** nowy R bez historii rozmowy otrzymał repo i punkt wejścia. Oczekiwania do pięciu pytań zapisano przed przekazaniem; [wyrocznia](evidence/archive-trial/p2/handoff-expectations.json), [obserwacja](evidence/archive-trial/p2/handoff-observation.json). R poprawnie odtworzył 5/5: cel, badany wariant, dowody/ograniczenia, zakres zgody, następny krok. Odczyt trwał 24 s czasu ściennego i objął 16 plików, w tym 4 z nadrzędnego repo. To nie pomiar aktywnej pracy człowieka. W chwili odczytu pełna regresja trwała; R słusznie nie nadał jej wyniku pass.

**Wynik procesu jest mieszany.** Kontekst dało się odzyskać bez pytania U, ale R musiał rozstrzygnąć trzy niespójności: stary nagłówek „przed kodem”, opóźniony PLAN/STAN oraz dawną regułę autorstwa commitów. W jednej rundzie uporządkowano bieżący punkt wznowienia, oznaczono historię i zsynchronizowano mapę; reguła commitów otrzymała odnośnik do późniejszego istniejącego polecenia U. Nie wymyślono nowego zatwierdzenia. **5/5 nie oznacza spełnienia kryterium użyteczności ani oszczędności czasu U.**

| Obserwacja | Praktyczny wniosek do projektu nadrzędnego |
|---|---|
| Replay ma historyczny wynik, a przywrócony obiekt ma bieżący stan active. | Przy późniejszym CLI rozdzielić identyfikację polecenia, dowód jego wykonania i aktualny stan. Zgoda nie jest bezterminową licencją na powtarzanie skutku. Nie zmieniamy teraz modelu v0.7. |
| R znalazł regresje widoku Projekt i wysokości historii, choć testy archiwizacji przechodziły. | Lista wpływu obejmuje wszystkich konsumentów nowej migawki, także dotychczasowe preferencje/UI. Zielone testy nowej funkcji nie zastępują przeglądu wpływu. |
| B1 zachowuje rzeczywiste dane P2; B0 pozostaje niedopuszczalne. | Dowód zgodności odnosić do konkretnego kodu i formatu danych; sam commit/tag lub backup nie potwierdza bezpiecznego powrotu. |
| 16 plików i trzy niespójności przy odtwarzaniu pięciu odpowiedzi. | Przed kolejną próbą aktualizować jeden wskazany punkt wznowienia; mapa nadrzędna linkuje wynik, nie powiela całego statusu. To kandydat do sprawdzania spójności E5, nie powód do nowego etapu naprawczego. |

**Koszt i granice:** ręcznie utrzymane dokumenty produktu w P2: SPEC, DESIGN, ACCEPTANCE.feature, rejestr PROBA, makieta HTML oraz korekta WSPOLPRACA; TRACE wygenerowany. Nadrzędne PLAN/STAN/dokument próby i wpis katalogu aktualizowane dla nawigacji. Surowe logi, manifesty, skrypty odtworzenia i dwie recenzje są dowodami, a nie kolejnymi dokumentami zamiaru. Ten narzut jest zauważalny; nie mamy podstaw twierdzić, że jest już optymalny. Nie wykonano pomiaru kosztu U ani porównania z pracą bez procesu. W P2 nie potrzebowano nowej decyzji U po poleceniu wykonania.

**ARC-DA11 / decyzja agenta:** wnioski przekazać do już zaplanowanych E3–E5 i zakończyć próbę po P3/P4 oraz jednej rundzie korekt, bez tworzenia N4, systemu śledzenia dla samej próby czy kolejnego API. Powód: archiwizacja jest narzędziem badania kontroli zmian, a nie nowym celem projektu.

**Otwarte:** A — P3/P4: pełne przełączenie testowych kohort, uzgodnienie poleceń w toku i usunięcie zbędnego przejściowego kodu/flagi z testami i R; potem zbiorczy wynik również z ograniczeniami. U — ocena wyglądu/użyteczności i progi narzutu przed ich użyciem jako bramki; odbiór całej próby pozostaje osobny. A — po próbie powrót do pozostałego E3, potem E4/E5 zgodnie z nadrzędnym PLAN. N1–N3 nie uzyskały odbioru przez samo wykonanie P2.


## Kontrakt P3 — wykonanie przez nowego agenta, 2026-10-29

**ARC-Z21 / źródło zlecenia:** U: „Ty bedziesz wiedzial jak to zrobic bo pamietasz. Przemysl czy mozemy to dac subagentowi bez specjalnej wiedzy o procesie?”, następnie „wykonaj Dalej”. Przyjęta metoda: nowy wykonawca bez historii rozmowy wykonuje P3 z repozytorium i punktu wejścia; osobny R ocenia wynik przed P4. U wcześniej upoważnił lokalne zmiany w gałęzi próby. Nie jest to odbiór P2/P3 ani zgoda na push, produkcję i osobiste ustawienia. Przesłany zrzut P2 pokazał czytelny układ bez zauważonych przez A problemów blokujących; sam zrzut nie jest jawnym odbiorem U.

**Cel P3:** doprowadzić obie testowe kohorty do kompletnej migracji i włączonej archiwizacji, rozliczyć znane operacje oczekujące i przedstawić sprawdzalny dowód gotowości do P4. **Cel doświadczenia:** ustalić, czy nowy kompetentny wykonawca potrafi wykonać przyrost korzystając z zapisanych reguł i zamiaru, bez pamięci poprzednika.

**Zakres i granice:** wyłącznie P3, w obecnym worktree produktu, na nowych izolowanych fixture. Nie zmieniać działającego demo P2, na którym użytkownik mógł już wykonać ręczne próby. Nie usuwać jeszcze flagi ani starej implementacji — to P4. Nie zmieniać process.yaml, nie budować ogólnego systemu wdrożeń, kolejki poleceń ani produkcyjnego CLI. Jeżeli istniejące operacje wystarczą, przyrost może polegać na odtwarzalnej procedurze, sprawdzeniu gotowości i testach; nowy kod domeny nie jest obowiązkowym celem. Minimalne rozszerzenie uzasadnić wymaganiem i listą wpływu przed kodem. Schemat i zachowane tagi B1/P2 pozostają historyczne.

### Oczekiwane wyniki, zapisane przed wykonaniem

| ID | Warunek i oczekiwanie |
|---|---|
| P3-01 | Nowe fixture odtwarzają punkt startowy P2: pilot on, kontrola off, retired=true, migracja częściowa, wpisy aktywne/archiwalne i notatki. Po wykonaniu P3 obie wskazane kohorty mają ekspozycję on, retired=true, brak zaległej migracji oraz katalog obejmujący wszystkie bieżące wpisy aktywne i archiwalne z prawidłowymi tożsamościami. Sama pusta kolejka nie wystarcza, jeśli brakuje nowo dodanego wpisu. Nazwy/ścieżki, notatki i skutki wcześniej wykonanych poleceń są zachowane. |
| P3-02 | Znane operacje w toku mają jawną listę zamiarów i wynik końcowy: stary wybór próbujący zapomnieć wpis odmawia; archiwizacja z utraconym potwierdzeniem odtwarza receipt; późniejsze restore nie jest cofnięte przez retry starego ID; nowe polecenie ze starą migawką odmawia i wymaga świadomego odświeżenia. Po rozliczeniu brak nierozstrzygniętej pozycji w tej liście. Nie deklarować wykrywania wszystkich poleceń nieznanych procesów ani trwałego odtwarzania ID z zamkniętego UI — produkt tego nie ma. |
| P3-03 | Przerwanie lub błąd między krokami/kohortami nie daje fałszywego globalnego sukcesu i nie cofa już poprawnych danych. Wynik częściowy identyfikuje stan każdej kohorty; ponowienie po usunięciu przyczyny prowadzi do P3-01 bez podwójnych skutków. Nie wymaga się transakcji atomowej między dwoma plikami ustawień. Granice współbieżności i warunek wstrzymania innych zapisów przy końcowym pomiarze są jawne. |
| P3-04 | Ocena gotowości wykrywa konfigurację off, niekompletny katalog/postęp, brakującą/niepoprawną kohortę i nierozliczone znane polecenie. Raport identyfikuje kod, schemat, pliki danych i konfigurację wraz z rewizją/hashami. Zmiana danych/konfiguracji po pass unieważnia zastosowanie starego dowodu; kontrolowany przypadek negatywny jest zapisany, a nowy pass wymaga ponownej weryfikacji. Nie utożsamiać snapshotu raportu z wieczystym stanem systemu. |
| P3-05 | Na końcowych danych obu kohort rzeczywisty model/UI umożliwia archive/restore, a stare wejście dalej odmawia. Zachować wynik kompatybilności magazynu B1 na danych zapisanych przez przełączone P3 i granicę B0; jawnie wskazać, że test magazynu nie uruchamia całego GUI B1. Rollback wyłącza ekspozycję na kopii, zachowuje politykę/dane; nie stosować starego backupu jako domyślnie bezstratnego powrotu. |
| P3-06 | Drugi wykonawca dostarcza rejestr zmian, dowody i jednoznaczny punkt wznowienia dla P4; źródła i testy przeglądu odpowiadają dostawie. Wynik techniczny oraz wynik przekazania pracy oceniane osobno; nie nadawać odbioru U. |

**DoD P3:** powiązane REQ/DES/AT w dotychczasowych dokumentach produktu i lista wpływu przed kodem; zachowaniowy RED dla nowych kontroli, GREEN oraz czułość na co najmniej błędne uznanie gotowości/stary dowód; odtwarzalne wykonanie P3-01–05 na rzeczywistym magazynie; pełna regresja dokładnego indeksu; niezależny R bez otwartych blokerów; zapisany wynik i ograniczenia P3-06. Przy zmianie samych dowodów po regresji wystarczy wykazać tożsamość kodu/testów i ponowić adekwatne kontrole dokumentacji. B1/P2 bez przesuwania tagów; dostawę P3 zachować osobnym lokalnym commitem/tagiem po recenzji. Brak nowego wyglądu oznacza brak potrzeby kolejnej makiety. Nie znosi to testu dostępności operacji w obu kohortach.

### Sposób przekazania i obserwacji

**ARC-DA12 / decyzja agenta:** wykonawca otrzyma `fork_turns=none`, jedno zlecenie P3, ścieżkę repo i punkt wejścia. W repo znajduje wszystkie oczekiwania i ograniczenia, może czytać źródła nadrzędne wskazane linkami. Nie dostaje ukrytej listy pułapek ani instrukcji rozwiązania. Ma ogólne kompetencje inżynierskie; „bez specjalnej wiedzy” oznacza brak historii projektu, nie brak umiejętności programowania. To celowe wykorzystanie zapisanej wiedzy P0–P2.

Przed kodem wykonawca zapisuje w tym rejestrze krótkie własne rozumienie: cel, obowiązująca reguła, wariant/baza, granice zgody i najbliższa dostawa. Prowadzi krótką listę potrzebnych wyjaśnień i decyzji technicznych oraz czas ścienny pracy; na końcu podaje wykorzystane pliki i brakujące informacje. Nie tworzymy kolejnej ręcznej bazy śledzenia. Test nie ma zatwierdzonego limitu czasu ani liczby plików; aktywny czas człowieka pozostaje niezmierzony.

Root nadzoruje zakres i prowadzi obserwację interwencji. Po przekazaniu nie edytuje równolegle plików produktu ani nie podpowiada implementacji. Każda wiadomość merytoryczna do wykonawcy po starcie trafia do rejestru: powód, treść, czy informacji brakowało w repo. Zwykłe nadanie zadania, narzędziowe zezwolenie sandboxa i wynik odrębnej recenzji rozróżniamy od podpowiedzi z pamięci. Nie ukrywamy zmian kontraktu po starcie.

Osobny R z czystym kontekstem, zorganizowany przez root, oceni finalny materiał, własne próby negatywne, zgodność z P3-01–06 i użyteczność punktu wznowienia. Wykonawca może przygotować commit specyfikacji i kandydat dostawy, ale nie ogłasza własnej niezależnej recenzji. Root organizuje jedną rundę poprawek; konieczna dalsza korekta krytyczna nie może zostać przemianowana na pass dla dotrzymania limitu. P4 nie rozpoczyna się w ramach tego zlecenia.

**Punkt wznowienia:** A-root — zapisać kontrakt i przekazać P3 nowemu wykonawcy; A-wykonawca — specyfikacja, TDD, odtwarzalne wykonanie i raport; R — niezależna recenzja przed lokalną dostawą P3; U — późniejsza ocena całej próby i kosztu. Po ocenie P3 następne P4, następnie końcowa ocena próby i powrót do E3–E5.


## P3 — zapis wykonawcy przed kodem

**ARC-Z22 / A-wykonawca, 2026-10-29:** odtworzone rozumienie: celem jest sprawdzalne domknięcie przełączenia dwóch testowych plików i przekazanie P4, a równolegle badanie odtwarzalności pracy bez pamięci poprzednika. Obowiązuje trwałe wycofanie zapominania, niezależne od flagi. Baza wykonania 26e1256; B1 5dafd1e i P2 ea81d9c pozostają niezmienne. Zgoda obejmuje lokalny worktree/commity, bez push, instalacji, danych osobistych i P4. Najbliższa dostawa: specyfikacja, testy/procedura i dowody do odrębnego R, dopiero potem tag P3.

**ARC-DA13 / decyzja techniczna przed kodem:** publiczne operacje P2 wystarczają; implementacja procedury pozostaje w katalogu dowodów, bez nowego modułu domeny i UI. Lista wpływu: SettingsStore (CAS/guard/preferencje), ArchiveService (katalog, migracja, receipts), model/MainWindow/ArchiveDialog (dostępność obu kohort), NoteStore (bajty), testy traceability i dokumenty REQ/DES/AT. Nie zmieniam tych kontraktów; kontroluję ich złożenie. Nowa kontrola gotowości musi odrzucać pusty pending z brakującym wpisem; fingerprint obejmie także preferencje i znane zamiary. Jawny krok odświeżenia odrzuconego nowego zamiaru jest decyzją scenariusza, nie automatyczną zgodą na retry.

**Wyjaśnienia:** brak luk wymagających U/root przy odtworzeniu. Historyczne instrukcje UI/testów czytane w świetle aktualnego kontraktu P3. Pierwszy zapisany punkt pomiaru przed kodem: 20:35:47 UTC; wcześniejszy odczyt nie ma własnego pomiaru czasu. Raport końcowy poda zmierzony przedział A, nie będzie to pełny czas od nadania ani aktywny czas U. Root dostał tylko informację o odtworzeniu zakresu; nie otrzymano podpowiedzi rozwiązania. Dalej: commit specyfikacji po kontroli indeksu, zachowaniowy RED.

**ARC-Z23 / A-wykonawca:** specyfikacja zapisana w e8f03d2 po 22 testach traceability dokładnego indeksu. Pierwszy `git add` odmówił dostępu do administracyjnego indeksu worktree; narzędziowe zezwolenie sandboxa umożliwiło zapis, bez merytorycznej interwencji root. Pierwszy przebieg traceability przed skutecznym add dotyczył starego indeksu i nie jest dowodem nowej specyfikacji; właściwa kopia została sprawdzona ponownie. RED kontroli: 9 porażek asercji na celowo pustej kontroli gotowości (nie brak importu/API). Pierwsza implementacja odwołała się do nieistniejącego Settings.schema_version: 12 failed, zachowane initial-implementation-error.log; poprawiono odczyt schematu z JSON. GREEN: 15 testów procedury plus 22 traceability. Nowe próby harmonogramów/UI nie mają osobnego historycznego RED; nie przypisujemy go za brak API.

**ARC-Z24 / A-wykonawca:** procedure.py pozostaje wyłącznie pomocnikiem próby; brak zmiany źródeł produktu. Jawna lista czterech zamiarów per kohorta powstaje przed przełączeniem. Osobny atomowy dziennik rozliczeń nie jest kolejką aplikacji: crash po skutku przed rozliczeniem ponawia receipt; zapis decyzji odświeżenia poprzedza nowy skutek. Kontrola obejmuje także serializowany raport JSON i zmiany kodu. Mutant pomijający kompletność katalogu oraz mutant ufający dawnemu pass wykryte asercjami (mutants.json); kod dostawy bez mutantów.

**ARC-Z25 / A-wykonawca:** run_trial.py wykonał P3 na nowych fixture: pilot on/control off i partial → przerwanie między kohortami → partial z gotowym pilotem → retry bez zmiany bajtów pilota → obie gotowe. Dodatkowy wpis zgodny z zapisem B1, spoza pierwotnego pending, został skatalogowany. Dawny raport po zmianie motywu kontroli odrzucony, nowy pass uzyskany po ocenie. Końcowe dane: artifacts/archive-trial/p3-reviewed-candidate w repo procesu. Rzeczywiste composition root/UI na kopiach obu kohort wykonały archive/restore i odmówiły starego wejścia; zachowały notatki. B1 z niezmiennego commita przeszedł zmianę trzech preferencji i odmowę forget na kopiach danych P3 po disable; B0 utracił dane i przyjął forget, więc odrzucony. To kontrola magazynu B1, nie całego GUI B1. Pierwszy przebieg p3-run-1 pozostaje lokalnym historycznym wykonaniem; finalny wiąże zamknięty komplet skryptów.

### Odtworzenie P3 i granice dowodu

**Po P4 instrukcja historyczna:** poniższe komendy wykonuj na wyeksportowanym `trial-archive-p3`, nie na źródłach P4. Aktualny skrypt P4 sam eksportuje ten niezmienny kod do osobnego katalogu. Historyczny gate P3 nie potwierdza kodu P4.

Z worktree, po zatrzymaniu innych zapisów do wskazanych testowych plików:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python packages/vcs_lite/docs/evidence/archive-trial/p3/run_trial.py /tmp/vcs-p3-new
p3_mutant_copy=$(mktemp -d /tmp/vcs-p3-mutants.XXXXXX)
cp -R packages/vcs_lite "$p3_mutant_copy/package"
PYTHONDONTWRITEBYTECODE=1 /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python "$p3_mutant_copy/package/docs/evidence/archive-trial/p3/run_mutants.py"
```

Pierwsza komenda wymaga nieistniejącego katalogu, sesji graficznej Tk i zachowanego repo Git z tagiem B1. Mutanty uruchamiać w utworzonej powyżej kopii pakietu: skrypt zapisuje raporty obok siebie, więc uruchomienie go w repo nadpisałoby historyczne dowody i ich hashe. Raporty ponowienia pozostają w kopii; nie zastępują materiału dostawy. Tworzy wyłącznie testowe repo i osobne settings; nie używa domyślnej konfiguracji. Raporty w evidence/archive-trial/p3 zawierają start, partial, ready-final, negatywny stale-evidence, b1-b0 i ui. `final-data/` przechowuje bajty końcowych danych/notatek dla audytu; bezwzględne ścieżki w nich identyfikują oryginalny fixture, dlatego przeniesienie plików nie jest odtworzeniem gotowego środowiska. Do odtworzenia służy powyższy skrypt na nowych danych.

`procedure.applicable(report, cohorts)` ponownie odczytuje obie kohorty i porównuje całość wiązania danych/kodu z raportem. Nawet późniejszy poprawny zapis preferencji, zmiana notatki, listy znanych zamiarów lub kodu odbiera zastosowalność poprzedniemu pass. Raport pozostaje historycznym wynikiem. Ocena wymaga wstrzymania pozostałych zapisów; nie ma globalnego locka dwóch JSON ani obietnicy odporności na niewspółpracujący proces/ręcznego edytora. Nie wykrywamy nieznanych zamiarów procesów ani ID utraconych po zamknięciu UI. Zajęty lock/CAS i awaria zatrzymują bieżący krok, nie powodują automatycznej zgody na nowy zamiar. Pomiary nie są odbiorem wyglądu ani użyteczności.

Rollback: wyłącznie na kopii bieżących danych zakończyć nowe operacje, odczytać świeżą migawkę i wykonać disable_archive_exposure; zachować retired, katalog, receipts i notatki. Uruchomić zgodny magazyn B1 z tagu trial-archive-b1; nie używać B0 ani starego backupu jako domyślnie bezstratnego powrotu. B1 nie ma nowych komend archiwizacji. Procedura check_b1.py wykonuje kontrolowany wariant obu kohort i zachowuje oryginały.


**ARC-Z26 / A-wykonawca:** pierwszy pełny indeks: 798 passed, 2 failed (86,76 s). Oba błędy należały do nowego testu UI: szukał literalnego „alpha”, podczas gdy fixture bez .git poprawnie pokazuje „alpha — niedostępne”. Korekta wybiera tę samą nazwę z opcjonalnym dopiskiem; nie zmienia kryterium operacji, modelu ani produktu. Osobny rzeczywisty smoke używa zainicjalizowanych repo. Po korekcie 2/2 UI passed; ponowiono run_trial na nowym p3-reviewed-candidate, aby fingerprint obejmował finalne testy. Pierwszy log zachowano; nazwa katalogu oznacza kandydata przeznaczonego do R, nie przeprowadzoną recenzję. Pełna regresja końcowego indeksu zakończyła się przed restartem: 800 passed w 88,03 s; wynik odzyskano i związano z dostawą w ARC-Z27.


## Kandydat P3 i przekazanie do R

| Kryterium | Materiał i ograniczenie |
|---|---|
| P3-01 | start.json → partial.json → ready-final.json, final-data oraz test_at_vcs_079; zachowanie notatek, nazw/tożsamości i beta w archiwum. Nowy wpis poza kolejką i dodatek po pustym pending są katalogowane. |
| P3-02 | Po cztery jawne pozycje w intents.json obu kohort: legacy refused (stara i świeża rewizja), lost_ack replayed, retry_after_restore replayed_active, stale_new refused_then_refreshed. Decyzja świadomego odczytu zapisana przed wykonaniem new-ghost. Test_at_vcs_080 oraz crash przed rozliczeniem; brak twierdzenia o nieznanych procesach. |
| P3-03 | partial.json pokazuje gotowy pilot i niegotową kontrolę, powtórzenie nie zapisuje ponownie pilota. Dodatkowo test błędu zapisu kontroli i test utraty potwierdzenia dziennika. Brak atomowości dwóch plików. |
| P3-04 | Osiem odmian negatywnych, serializowany raport, zmiana preferencji i kodu; stale-evidence.json, mutant-ignore-catalog i mutant-trust-stale-pass. Snapshot wymaga zatrzymania innych zapisów. |
| P3-05 | ui.json: rzeczywisty composition root i przyciski obu kohort na kopiach; dwa testy UI sprawdzają także wpis niedostępny. b1-b0.json: trzy preferencje, guard i zachowanie danych rzeczywistego magazynu B1, B0 odrzucony. Bez GUI B1 i bez odbioru U. |
| P3-06 | Ten rejestr i manifest, specyfikacja e8f03d2, źródła produktu bez zmian. Własne kontrole A nie są niezależną recenzją; R organizuje root. |

**Wynik przekazania pracy / obserwacja A:** trwały kontrakt wystarczył do wyboru minimalnego przyrostu bez pytań o upoważnienie lub rozwiązanie. Nie dostałem merytorycznej podpowiedzi root i nie korzystałem z rozmowy poprzednika. To samoopis wykonawcy; osobną ocenę skuteczności prowadzi root/R. Niespójności dawnych punktów wznowienia są oznaczone jako historyczne, więc nie zmieniły zakresu. Pozostaje koszt długiego punktu wejścia i dokumentów historycznych: przyrost nie dotyczył większości ich UI. Nie ma pomiaru aktywnego czasu U ani podstaw do deklaracji oszczędności. Brakujące informacje: brak blokującej luki dla P3; nadal brak odbioru U/progów kosztu oraz niezależnego werdyktu R.

**Wykorzystane źródła:** PROMPT-STARTOWY, WSPOLPRACA, PROBA-ARCHIWIZACJI, odpowiednie fragmenty SPEC/DESIGN/ACCEPTANCE/TRACE, RETROSPEKTYWA, UI-REFERENCE/PROPOZYCJA-szukaj/MANUAL-UI jako historyczne zasady; nadrzędny docs/PROBA-ZMIANY-ARCHIWIZACJA. Implementacja: core/archive.py, core/settings.py, core/gitcli.py, ui/archive_dialog.py, ui/main.py, testy ui/test_archive_dialog.py, ui/test_main_window.py, conftest.py, test_traceability.py i traceability.py. Odtworzenie dowodów P2: make_demo.py, check_b1.py, smoke_ui.py, run_mutants.py; P1 check_release.py; oba pyproject.toml. Historia/tagi i indeks worktree sprawdzone przez Git. Nie czytałem całych historycznych makiet HTML/PNG: bez zmiany wyglądu bieżący kontrakt P3 nie wymaga nowej makiety; nie deklaruję odbioru wizualnego.

| Otwarte | Właściciel | Następny krok |
|---|---|---|
| Niezależna ocena kandydata P3 | root / R | Ocenić finalny manifest, P3-01–06 i własne próby negatywne; wynik i ewentualną rundę korekt wpisać tutaj. |
| Dostawa P3 | root / A | Po recenzji bez blokerów zachować osobny commit/tag trial-archive-p3; nie przesuwać B1/P2. Commit kandydata nie jest tagiem zaakceptowanej dostawy. |
| P4 | A po osobnej ocenie P3 | Zdefiniować zakres usunięcia przejściowego kodu/flagi i zgodność po tej zmianie, następnie specyfikacja/testy/R. W P3 nie usunięto flag ani starego wejścia. |
| Odbiór i koszt całej próby | U | Późniejsza ocena użyteczności i narzutu; techniczny pass nie zamyka N1–N3/E3 ani całej próby. |


## Wznowienie po restarcie i kompletny kandydat do R

**ARC-Z27 / A-wykonawca wznowienia, 2026-10-29:** root zlecił nowemu wykonawcy bez historii rozmowy wznowienie P3 z PROMPT-STARTOWY, sprawdzenie zakończonych działań przed ich powtarzaniem i dostarczenie kompletnego kandydata do osobnego R. To interwencja organizacyjna po restarcie środowiska, bez podpowiedzi implementacji i bez zmiany kontraktu. Nie korzystałem z innych agentów ani ich historii. Odtworzone: P3 domyka dwie izolowane kohorty i rozlicza cztery znane zamiary; retired pozostaje trwałe, B1/P2 zachowane, bez P4, push, instalacji, danych osobistych ani zmian oryginalnego checkoutu. Stan wejściowy: HEAD e8f03d2, 32 pliki staged, dodatkowa zmiana rejestru oraz nieśledzony full-index.log. Nie zastąpiono zastanych zmian. Przy dodawaniu manifestu sandbox odmówił zapisu index.lock w administracyjnym katalogu worktree poza obszarem zapisu; narzędziowe zezwolenie umożliwiło zapis wyłącznie wskazanych plików indeksu próby, bez ingerencji w oryginalny indeks i bez porady merytorycznej root.

**Wynik odzyskania:** full-index.log zawiera ukończone **800 passed w 88,03 s**, bez skip. Zachowany eksport indeksu wskazany przez /tmp/p3-final-index-path zawiera te same 117 plików źródeł, testów, skryptów P3 i konfiguracji co ready-final.json, bieżący indeks oraz worktree. Własna kontrola odczytu 20:49:08 UTC potwierdziła aktualną zastosowalność ready-final, identyczność zachowanych final-data z właściwymi fixture i niezmienione tagi B1/P2; wynik w [recovery-check.json](evidence/archive-trial/p3/recovery-check.json). Nie powtarzano zakończonego przełączenia, UI, B1, mutantów ani pełnej regresji. Uzupełnienia dotyczą rejestru, manifestu i dowodów; kontrola dokumentacji dokładnego końcowego indeksu zostaje zapisana w recovery-traceability.log. To kontrola wykonawcy, nie niezależny R.

**Materiał recenzji:** diff od specyfikacji e8f03d2, [manifest P3](evidence/archive-trial/p3/manifest.json), procedura i skrypty w tym samym katalogu, test_archive_p3.py i test_archive_p3_ui.py, oraz tabela P3-01–06 powyżej. Manifest wiąże kod z raportami i pełną regresją; hash własny manifestu nie jest wpisywany do niego. Finalny commit kandydata jednoznacznie zamyka materiał do R. Tag trial-archive-p3 dopiero po niezależnej recenzji bez blokerów; samo ukończenie kandydata nie spełnia jeszcze pełnego DoD P3.

**Obserwacja wznowienia:** dokumenty wystarczyły do odtworzenia zakresu i rozpoznania pracy zakończonej przed restartem. Brakujący manifest oraz nieaktualne zdanie „regresja w toku” wymagały powiązania logu z zachowanym eksportem i hashami, a nie ponownej implementacji. Wykorzystano punkt wejścia/WSPOLPRACA/rejestr, SPEC/DESIGN/ACCEPTANCE/TRACE, nadrzędny dokument próby, skrypty i testy P3, conftest/test_traceability, konfiguracje pakietu/repo oraz historię/tagi/indeks i zachowane pliki fixture. Nie zgłoszono blokującej luki. Pierwszy dokładny pomiar czasu tego wznowienia: 20:48:21 UTC; wcześniejszy odczyt nie ma własnego pomiaru, więc nie deklarujemy pełnego czasu ani aktywnego czasu U. Koniec mierzonego przygotowania i przekazania zapisano w manifest. Okres poprzedniego wykonawcy zaczyna się od 20:35:47 UTC; restart rozdziela wykonawców i nie stanowi ciągłego pomiaru pracy człowieka.

**Dalej / root i R:** niezależnie ocenić zamknięty kandydat i własne próby negatywne; wynik i ewentualną rundę korekt wpisać do rejestru. Po domknięciu R zachować dostawę P3 commitem/tagiem. Dopiero wtedy osobne P4; odbiór U i pomiar kosztu pozostają otwarte.


**ARC-Z28 / jedna runda korekt po R, 2026-10-29:** root przekazał ustalenia niezależnego p3_independent_reviewer z /tmp/p3-independent-review/review_cases.py i negative-cases.log. R1: brak revision w legacy kontroli powoduje KeyError zamiast partial po ukończeniu pilota (blokuje P3-03). R2: brak refresh_decision w już rozliczonym stale_new unieważnia stary dowód, lecz świeża ocena nie odmawia (P3-04 / REQ-VCS-055). To wynik recenzji, nie porada z pamięci ani zmiana zakresu. Przed poprawką zapisujemy testy zachowania; poprawa pozostanie w pomocniku próby i jego testach, bez źródeł produktu. Decyzja techniczna A: jawna walidacja struktury znanych zamiarów wspólna dla rozliczenia i oceny; zapis odświeżenia wymagany także dla rozliczonego zamiaru. Lista wpływu: procedure.py, test_archive_p3.py, TRACE oraz wykonane ponownie raporty/dowody P3 i manifest. Stare dowody kodu pozostają historyczne w a609528; po zmianie skryptu konieczne nowe wykonanie i pełna regresja indeksu.


**ARC-Z29 / wynik korekty A:** zachowaniowy RED obejmuje 7 porażek: trzy postacie niekompletnego rekordu przerwały switch wyjątkiem zamiast partial, cztery postacie brakującej/niepoprawnej decyzji dały nowy pass. Wspólny read_intents waliduje tylko strukturę czterech znanych zamiarów, wymagane pola/rozstrzygnięcia oraz niepusty tekst decyzji końcowego stale_new. ValueError trafia do istniejącego raportu częściowego; brak szerokiego maskowania wyjątków. GREEN: 44 testy core/traceability oraz 2 oryginalne reprodukcje R wykonane przez A. Rozszerzony fixture testowy, który sam konstruuje stan ukończony, otrzymał jawny zapis decyzji. Oba mutanty wykryte ponownie. Nie zmieniono żadnego pliku src/.

Pełny pierwszy raport R przekazano przez root jako /tmp/p3-independent-review/REVIEW.md i zachowano w [first-review.md](evidence/archive-trial/p3/first-review.md): dotyczy wyłącznie a609528, nie poprawek. Dodatkowa nieblokująca uwaga R o nadpisywaniu raportów mutantów rozliczona w instrukcji odtwarzania przez kopię pakietu. To druga wiadomość w tej samej rundzie z wynikiem recenzji, bez nowego zakresu ani porad z pamięci root.

Wykonano nowy run_trial na osobnym artifacts/archive-trial/p3-corrected-candidate: obie kohorty gotowe, kontrolowane partial/retry, zmiana preferencji unieważnia pass, UI obu kohort oraz zgodność B1/odrzucenie B0 zaliczone. Nowe start/partial/ready/final-data/b1-b0/ui i mutanty zastępują bieżący materiał, a poprzedni komplet pozostaje w a609528. recovery-check.json, recovery-traceability.log, green-core.log, green-ui.log oraz logi wcześniejszych błędów są dowodami historycznymi; ich fingerprintów nie przedstawiamy jako zgodnych z poprawionym kodem. full-index-before-review.log zachowuje 800 testów starego kandydata. [correction-check.json](evidence/archive-trial/p3/correction-check.json) potwierdza zgodność nowego raportu z kodem, eksportem indeksu i danymi oraz odrzucenie starego raportu na zmienionym kodzie. Pełny wynik poprawionego indeksu i jego tożsamość zapisuje aktualny manifest. Domknięcie uwag przez R nadal oczekuje jego ponownej oceny.

**Końcowy kandydat po jednej rundzie korekt:** pełna regresja dokładnego indeksu **807 passed w 88.79 s**, exit 0, bez skip. Potwierdzono identyczność 117 plików kodu/testów/skryptów/config z eksportem regresji i nowym ready-final. Aktualny manifest rozdziela dowody końcowe od historycznych. Dalej root/R: ponowna ocena R1/R2 i tożsamości zamkniętego commita; dopiero po braku blokerów tag dostawy P3. P4 i odbiór U pozostają otwarte.


## Domknięcie P3 i wynik przekazania pracy — 2026-10-29

**ARC-Z30 / root:** niezależny R zakończył ocenę poprawionego kandydata **1193e5d4fb6674a1c539d43bb1fc3ec7907b21a9**. [Pierwszy raport](evidence/archive-trial/p3/review/REVIEW.md) dotyczy a609528 i zachowuje blokadę R1; [aneks](evidence/archive-trial/p3/review/ANNEX-1193e5d.md) zamyka R1/R2 oraz uwagę odtworzeniową. R niezależnie wykonał 44 testy procedury/traceability, obie własne reprodukcje, 6 dodatkowych błędnych rekordów, 10 przerwań dziennika z retry i dwa mutanty. Zweryfikował komplet kodu/testów/skryptów/config, dowody oraz dokładny zbiór końcowych danych. **Brak otwartych blokerów P3.** Pełna regresja poprawionego indeksu wykonawcy: **807 passed / 88,79 s**, bez skip. R sprawdził tożsamość tej regresji i dobrał własne próby do zmiany; nie przypisujemy mu ponownego wykonania 807 testów.

**Techniczny wynik:** obie testowe kohorty przełączone, katalogi kompletne, cztery jawne zamiary na kohortę rozliczone; awaria daje wynik częściowy i pozwala wznowić, a dawny dowód nie potwierdza zmienionego materiału. B1/P2 zachowane. Źródła produktu nie zmieniły się względem P2; nowa procedura i kontrole należą do próby. Nie powstało produkcyjne CLI ani nowa infrastruktura procesu. [Manifest kandydata](evidence/archive-trial/p3/manifest.json) wiąże materiał 1193e5d; [manifest dostawy](evidence/archive-trial/p3/delivery-manifest.json) dodaje recenzję, nadzór i końcowy punkt wznowienia, bez zmiany wykonanego kodu.

**Wynik doświadczenia:** wykonawca z czystym kontekstem odtworzył kontrakt, przygotował specyfikację i kod próby, obsłużył własne błędy i pozostawił przekazanie. Rzeczywisty restart środowiska przerwał go po ukończonej regresji; drugi wykonawca z czystym kontekstem odnalazł stan, powiązał dowody i dokończył kandydata. Następnie wykonał jedną rundę korekt niezależnego R. Nie było pytań o zamiar/upoważnienie ani podpowiedzi implementacyjnych root z pamięci rozmowy. Było operacyjne zlecenie wznowienia i dwie wiadomości przekazujące ustalenia tej samej recenzji. Pełny zapis: [supervision.json](evidence/archive-trial/p3/supervision.json). To udane przekazanie konkretnego zadania po uprzednim przygotowaniu jawnego kontraktu, nie dowód pracy bez wymagań lub bez nadzoru.

**Istotne ograniczenia i koszt:** obaj wykonawcy korzystali z tego samego lokalnego środowiska; wznowienie wykorzystało zachowany eksport indeksu i fixture poza Git. Nie sprawdziliśmy przeprowadzki na nową maszynę. Pierwszy kandydat miał lukę raportowania błędnego dziennika mimo 800 zielonych testów; niezależny R był potrzebny. Nadrzędny dokument nadal miał nieaktualny nagłówek — root usunął powielanie statusu i zastąpił je linkiem do tego rejestru. Root zlecił ponowny przegląd chwilę przed końcowym komunikatem wykonawcy, wskazując przejściowy db3d495; po końcowym 1193e5d jawnie skorygował materiał, a R sprawdził, że różnica to tylko dwie usunięte stare notatki fixture. Żaden wcześniejszy pass nie został automatycznie przeniesiony na inny kod. Te trudności są częścią wyniku, nie ukrytym sukcesem procesu. Nie mierzono aktywnego czasu U i nie przyjęto progów kosztu; liczba testów nie dowodzi oszczędności pracy człowieka.

**Praktyczny wniosek dla głównego celu:** konkretny zamiar, granice zgody, kryteria i trwały punkt wznowienia pozwoliły zmienić wykonawcę bez opowiadania historii od nowa. Współpraca nadal potrzebuje kontroli aktualności dowodów i niezależnej recenzji. Wiedza może być przenoszona przez pliki; jakość i niski narzut nie wynikają automatycznie z samego zapisywania wszystkiego. To wniosek do zaplanowanych E3–E5, bez zmiany modelu v0.7.

**Następny krok / A: przygotować kontrakt P4 w tym rejestrze** — określić co usuwa się ze starego kodu i flagi, co pozostaje jako jawna odpowiedź kompatybilności, jak uruchamia się nową konfigurację i jaki rollback jest nadal dopuszczalny. Następnie specyfikacja/TDD/R oraz końcowa ocena całej próby, również z ograniczeniami i narzutem. **U:** ocena użyteczności/kosztu i odbiór całej próby pozostają osobne. P4 nie uruchomiono w tym zleceniu; po domknięciu próby wracamy do pozostałego E3, potem E4/E5, bez nowego N4/frameworka.

## Kontrakt P4 przed kodem — 2026-10-29

**ARC-Z31 / zlecenie:** U: „wykoan p4. jako to zrobiss i jakie sa kryteria odbioru”. Baza `200e271` / `trial-archive-p3`, wyłącznie izolowany worktree. Root zlecił zapis kontraktu i niezależny przegląd przed implementacją. To wykonanie techniczne P4, nie odbiór całej próby przez U.

**ARC-DA14 / projekt decyzji agenta:** schemat 3 jest końcową granicą formatu. Usuwamy runtime `archive_enabled`, operacje prepare/enable/disable/activate i partiami wykonywany backfill. Polityka odmowy zapominania jest bezwarunkowa, więc nie potrzebuje przełącznika `delete_retired`. W schemacie 3 nie zapisujemy obu flag; zachowujemy katalog `archive_v1`, jego pusty `pending`, receipts, rozszerzenia i generation. Pusty pending pozostaje elementem formatu metadanych, nie steruje kodem migracji. To minimalna zmiana umożliwiająca starszym zgodnym wydaniom odmowę zamiast niejawnego przywrócenia starej reguły.

| ID | Wyrocznia odbioru technicznego P4 |
|---|---|
| P4-01 | Brak pliku: load pozostaje read-only. Pierwszy zapis/new start tworzy schemat 3 z kompletnym katalogiem, a archive/restore działa bez przygotowania/enable, także po restarcie. Zachowany wybór repo, notatki, preferencje. Dodanie nowego aktywnego repo uzupełnia katalog atomowo w tym samym zapisie. |
| P4-02 | Istniejący schemat 2 może przejść wyłącznie z ukończonego P3: obie flagi true, poprawne metadane, pusty pending i katalog równy bieżącym tożsamościom. Odczyt nie zapisuje; jawny start/upgrade zapisuje schemat 3 raz pod lock/CAS i zachowuje wszystkie wpisy, receipts, rozszerzenia, notatki. Ponowny start schematu 3 jest bez zapisu. Off, brak wpisu, pending lub uszkodzone metadane odmawiają bez zmiany bajtów. |
| P4-03 | Legacy schemat 1 jest odczytywany bez zapisu, a pierwszy zapis przenosi wszystkie znane aktywne wpisy do kompletnego katalogu schematu 3. Nie odzyskujemy nazw zapomnianych przed granicą. Niezależnie od starego formatu i flag model/set_repos/save odmawiają usuwania już obserwowanych wpisów i przywracania archiwalnych; dodawanie pozostaje możliwe. Stara ścieżka faktycznego zapominania zostaje usunięta. |
| P4-04 | Awarie przed atomowym replace, zajęty lock i nowe polecenie ze starą migawką nie zmieniają pamięci ani pliku. Replay znanego ID po restore zwraca historyczny receipt oraz stan active bez zapisu. Aktualne testy obejmują także błędy UI, notatki, tożsamość opóźnionego callbacka i preferencje. |
| P4-05 | Rzeczywiste SettingsStore z zachowanych B1 i P3 odrzucają schemat 3 bez zapisu, również gdy stary klient odczytał plik przed migracją. Poprzedni rollback B1/off po P4 nie jest dopuszczalny; B0 nadal niebezpieczne. Bez automatycznego downgrade ani starego backupu. Operacyjna reakcja: zatrzymać zapisujące instancje, zachować aktualne pliki i użyć zgodnego P4/naprawy naprzód. Nie obiecujemy dostępnego rollbacku binarnego po tej granicy. |
| P4-06 | Aktualne kod/testy/config, pełna regresja dokładnego indeksu, dowody i niezależny R dotyczą tego samego materiału. P1–P3 pozostają dowodami historycznymi w niezmienionych tagach; P3 readiness nie jest nazywane aktualnym dowodem P4. Manifest P4 identyfikuje wejście P3, dane końcowe i granicę rollbacku. |

**Warunek procedury wejścia P4 (uwaga R przed kodem):** parser sprawdza gotowość danych schematu 2, nie odtwarza i nie zatwierdza rozliczenia zewnętrznego dziennika znanych zamiarów. Przed importem operator próby najpierw zatrzymuje pozostałe instancje zapisujące te pliki, następnie sprawdza manifest/gate ukończonego P3 oraz zgodność wskazanych danych i przy nadal wstrzymanych zapisach wykonuje import. To warunek procedury, bez nowego runtime lub drugiego dziennika. B0 jest wykluczone już przed pierwszym zapisem 3: nie rozpoznaje schematu i sama nowa wersja nie powstrzyma ręcznie uruchomionego B0. Na niezmienionych danych nowego fixture P3 należy wykonać jego historyczny gate historycznym kodem, zachować raport, dopiero potem uruchomić P4.

**Lista wpływu przed kodem:** core/settings.py (format/read/save/start, wspólny lock/CAS, guard i katalog), core/archive.py (walidacja katalogu i końcowe komendy; usunięcie sterowania ekspozycją/backfillu), app/model.py (bezwarunkowy guard, dostępność adaptera zamiast flagi), ui/main.py (jawne przygotowanie konfiguracji przed modelem), ui/settings_dialog.py i ui/archive_dialog.py (dostęp do archiwum bez flagi). Układ okien pozostaje obecnym wzorcem P2; bez nowej makiety. Testy core/app/UI i historyczne skrypty P1–P3 wymagają rozliczenia poniżej. Notatki, GitCLI i pozostały produkt bez zmiany kontraktu.

### Jawna mapa historycznych testów

| Historyczny zbiór | Zmiana wynikająca z P4 / zachowany sens |
|---|---|
| test_settings.py: AT-001, DES-019, UC-01 | Zostają odczyt legacy, defaults/read-only, trwałość ustawień, błąd zapisu; oczekiwany format 3. Próba błędu I/O zmienia preferencję/dodaje wpis zamiast usuwać istniejący (usunięcie ma osobną odmowę). |
| test_archive_compatibility.py | Przypadki CAS/lock/stale/atomic/preferencje/guard pozostają na aktualnych danych 3. Historyczne AT-071 migracja do 2, aktywacja polityki i disable zastąpione AT-082–084: import legacy/P3, brak flag, odmowa starego kodu. Walidacja niegotowego 2 pozostaje negatywną granicą importu. |
| test_archive_commands.py | Zachowane restore/restart/notatki, złe ID/path/aliasy, replay, lost ack, lock i awaria komendy. prepare/enable/off oraz partiowy backfill i limit partii są historyczne (trial-archive-p2); ich bieżące odpowiedniki to start/import kompletnych danych, atomowy katalog dodatku i odmowa niekompletnego P3. |
| test_archive_model.py, test_model.py: zmiana wyboru | Próby opóźnionego callbacka usuwają widok rzeczywistym archive i przywracają restore, zamiast wycofanym set_repos. Przypadek wyboru nadal sprawdza zachowanie istniejącego widoku i odświeżenie nowego; próbę zapominania zastępuje jawna odmowa, nie omijanie guard. |
| test_archive_dialog.py, test_settings_dialog.py | Zostają istniejące UI/archive/restore/retry/odświeżenie/preferencje. Off nie ma już miejsca w działającym P4; zastępują go dostępność nowej konfiguracji oraz stale po zapisie innej instancji. Odznaczenie istniejącego wpisu odmawia i zachowuje otwarty dialog/wybór. |
| test_archive_p3.py, test_archive_p3_ui.py | Procedura przełączania on/off jest historyczna i wykonywalna na tagu trial-archive-p3. Bieżące testy zastępują ją importem końcowych danych P3, negatywnymi granicami gotowości, zachowaniem obu kohort/UI i sprawdzeniem nieaktualności historycznego dowodu. Nie przenosimy wyniku 807 testów na P4. AT-079–081 pozostają udokumentowanymi historycznymi scenariuszami; aktualne AT-082–085 określają P4. |

Zmiany funkcji testowych zostaną wymienione w końcowym diff/rejestrze; nie obniżamy wymagań CAS, receipts, ochrony tożsamości ani braku półzmian. Historyczne scenariusze przejściowe otrzymają status dormant i link do zachowanego tagu, zamiast fikcyjnego pass lub skip w bieżącej regresji. Pozostałe aktualne testy nie dostają wyjątków dla P4.

**DoD:** przegląd kontraktu → commit specyfikacji → behawioralny RED (nie brak API) → implementacja/GREEN, kontrola czułości guard/receipt lub granicy migracji, regresja dokładnego indeksu z sesją Tk → manifest/kandydat → niezależny R i jedna runda korekt. Tag dopiero po R. Root prowadzi nadrzędne PLAN/STAN. Odbiór użyteczności i kosztu U pozostaje otwarty. Historyczny punkt przed kodem: kontrakt oczekiwał R, kod był niezmieniony; wynik przeglądu i bieżące wykonanie w końcowej sekcji P4.


## P4 — wykonanie i kandydat, 2026-10-29

**ARC-Z32 / spec przed kodem:** pozytywny niezależny przegląd kontraktu po korekcie C1: parser nie rozlicza zewnętrznych zamiarów, procedura najpierw zatrzymuje innych writerów, następnie sprawdza gate/tożsamość P3 i importuje. Raport [contract-review.md](evidence/archive-trial/p4/contract-review.md). Spec commit e6c39ae; 22 testy traceability dokładnego indeksu passed. RED: 13 oczekiwanych porażek zachowania, 3 kontrole już passed; brak porażek braku API/importu. [red.log](evidence/archive-trial/p4/red.log).

**ARC-Z33 / implementacja:** format 3, bez pól runtime obu flag i bez activate/disable/prepare/enable/migrate_batch; jedyne tekstowe odwołanie do flag w src to walidacja granicy formatu. Katalog i receipts waliduje wspólna funkcja settings/archive; nowy wpis katalogowany w tym samym zapisie. start() jawnie zapisuje nową/legacy/P3 konfigurację przed modelem, a format3 po restarcie nie zmienia bajtów. Stare set_repos nadal dodaje, lecz nigdy nie zapomina. Zachowany układ UI; dostępność wynika z adaptera, nie ustawień.

**Rozliczenie testów:** funkcje przejściowe wymienione w [replaced-test-functions.json](evidence/archive-trial/p4/replaced-test-functions.json) zastąpiono według mapy przed kodem. AT-071/073/077–081 są dormant jako historyczne kontrakty (testy wspólnych zachowań pozostają). Dawne test_archive_p3.py i test_archive_p3_ui.py są w niezmiennym tagu; bieżąca regresja sprawdza test_archive_final.py i test_archive_final_ui.py. Odtworzone 44 historyczne testy procedury/traceability na eksporcie P3 passed, oddzielnie od P4. Próby callbacków wykonują rzeczywiste archive/restore. Test wyboru sprawdza dodanie i zachowanie starego widoku; osobny test odmowy zachowuje brakujący wpis. Kontrolowane błędy zapisu modelu/dialogu dodają nowy wpis, aby dotrzeć do I/O zamiast zatrzymać się wcześniej na guard.

**ARC-Z34 / próby i własne błędy przygotowania:** 115 testów core/model/trace i 102 testy UI/model passed przed końcową regresją. Pierwszy selektywny przebieg UI miał zły import pomocnika; przeniesiono go do tests/archive_fixtures.py. Następny zatrzymano, ponieważ nowa próba odmowy otworzyła modalny messagebox; zastosowano istniejący wzorzec atrapy i sprawdzono treść oraz zachowanie wyboru. Root zauważył stojący log już po przerwaniu przez wykonawcę. Smoke początkowo wybrał Menu zamiast MainWindow, potem próbował uruchomić dwa Tk w jednym procesie z cache fontów. Poprawiony test restartuje rzeczywisty proces. Zachowano logi tych błędów; nie są RED produktu ani pass. Kod produktu nie wymagał korekty wskutek tych usterek pomocników.

**Historyczny punkt przed kandydatem / A:** końcowe dowody P4 i regresja dokładnego indeksu były w przygotowaniu; potem manifest i zamknięty kandydat do niezależnego R. Dwa mutanty (usunięcie guard oraz akceptacja brakującego katalogu) wykryte z właściwego powodu. Bez tagu przed R. U nadal zachowuje odbiór użyteczności i kosztu całej próby.

**ARC-Z35 / końcowa weryfikacja kandydata:** pełna regresja dokładnej kopii indeksu: **800 passed w 83,56 s, bez skip**. Końcowy run_trial oraz dwa mutanty wykonano z tego samego eksportu; [execution-binding.json](evidence/archive-trial/p4/execution-binding.json) wiąże 118 plików źródeł/testów/skryptów/config. Źródła aplikacji są krótsze netto; nie dodano frameworka. [test-transition-map.json](evidence/archive-trial/p4/test-transition-map.json) rozlicza każdą usuniętą/dodaną/zmienioną funkcję testową względem P3; liczba testów nie jest metryką pokrycia. Historia P3 pozostaje osobno (44 testy), nie wlicza się do 800.

**Wynik P4-01–05:** nowy start, obie kohorty P3 oraz restart GUI działają z archiwizacją bez flag. Historyczny kod P3 najpierw utworzył nowe fixture i zaliczył własny gate; proces zakończył się przed odczytem/importem P4. Import zachował wszystkie wartości poza usuniętymi flagami, numerem schematu i podniesioną generacją. Zachowane notatki i stare receipts; replay archiwizacji po restore nie zmienia danych. Rzeczywiste moduły SettingsStore B1 oraz P3 odmówiły zarówno świeżego odczytu 3, jak zapisu starej migawki odczytanej przed migracją, bez zmiany bajtów. Rzeczywisty B0 na osobnych kopiach usunął metadane i wpisy, potwierdzając jego wykluczenie. To próba magazynów historycznych wydań, nie całego ich GUI. [result.json](evidence/archive-trial/p4/result.json), [p3-gate.json](evidence/archive-trial/p4/p3-gate.json), input/final-data i logi UI zapisują przedmiot.

**Start i odtworzenie:** najpierw zatrzymaj pozostałych writerów plików próby i sprawdź aktualny gate/tożsamość P3 historycznym kodem. Po spełnieniu warunku `SettingsStore(path).start()` lub zwykłe `python -m vcs_lite.ui.main --settings <izolowany/settings.json>` przechodzi do 3. Brak pliku tworzy puste archiwum; legacy1 zachowuje znane aktywne wpisy; niegotowe2 odmawia. Od tej granicy rollback B1/off jest wycofany: zatrzymaj operacje, zachowaj bieżące pliki/notatki i użyj zgodnego P4 albo naprawy naprzód. Brak bezstratnego downgrade i brak ochrony przed dowolnym ręcznie uruchomionym B0. Nigdy nie uruchamiaj próby bez jawnego `--settings`.

Odtworzenie całego dowodu P4 (nowy, nieistniejący katalog, interpreter i sesja Tk jak w P0), z katalogu worktree:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=packages/vcs_lite/src /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python packages/vcs_lite/docs/evidence/archive-trial/p4/run_trial.py /tmp/vcs-p4-new "$PWD"
PYTHONDONTWRITEBYTECODE=1 /Users/michal/PycharmProjects/byte-brewery/.venv/bin/python packages/vcs_lite/docs/evidence/archive-trial/p4/run_mutants.py /tmp/vcs-p4-new-mutants
```

Skrypty zapisują wyłącznie nowe katalogi wyjściowe i kopie; nie nadpisują dowodów w repo. run_trial eksportuje niezmienny commit P3 z lokalnej historii i nie używa osobistych ustawień. input/final-data to zachowane bajty z pełnymi ścieżkami oryginalnych fixture, nie przenośne gotowe środowisko. Przeniesienie samych plików nie odtwarza gate; służy do tego skrypt. Manifest rozróżnia aktualne dowody końcowe od historycznych logów przygotowania.

**Punkt wznowienia po kandydacie / root i R:** kod/testy/dowody P4 gotowe do niezależnej oceny zamkniętego commita, bez finalnego tagu. P4-06 oczekuje R. Po ewentualnej jednej rundzie korekt ponownie związać materiał; dopiero R bez blokerów umożliwia techniczną dostawę. Po technicznym P4 root rozlicza całe P0–P4 wraz z ograniczeniami doświadczenia i wraca do istniejącego E3–E5. U nadal decyduje o użyteczności/narzucie i odbiorze; testy nie zastępują tego podpisu. Brak nowych badań dla wymuszenia dodatniego wyniku, push/instalacji/zmian osobistych danych nie wykonano.


## Domknięcie P4 i wynik całej próby — 2026-10-29

**ARC-Z36 / root:** niezależny R ocenił zamknięty kandydat **7e2c1fd0030d5e696846641fcbb0dd257001d2f7** bez otwartych blokerów technicznych P4. [Raport R](evidence/archive-trial/p4/review/REVIEW-7e2c1fd.md) potwierdza P4-01–06: 115 własnych testów core/model/trace, 24 UI, 102 własne odmowy z kontrolą bajtów, poprawne replay/dodanie i rzeczywiste stare magazyny, odtworzenie P3→P4/UI/restart oraz oba mutanty. R sprawdził 118 plików wykonanego materiału, 5 dokumentów i 41 dowodów oraz wejście/wyjście P3. Pełne **800 passed / 83,56 s, bez skip** wykonał autor na dokładnym indeksie; R zweryfikował tożsamość i wykonał własny dobrany zestaw, nie przypisujemy mu ponownej pełnej regresji.

**R-P4-D1 zamknięte aneksem ewidencji:** mapa kandydata liczyła tylko treść funkcji i pomijała dwie zmiany parametrów dekoratorów. Prawidłowe pełne AST: **20 usuniętych, 17 dodanych, 16 zmienionych, 650 niezmienionych funkcji**. Obie dodatkowe zmiany wynikają z kontraktu P4; [audyt R](evidence/archive-trial/p4/review/test-transition-audit.json) i raport wyjaśniają je. Mapa/manifest kandydata pozostają historyczne, z tą jawną korektą wskazaną w [manifeście dostawy](evidence/archive-trial/p4/delivery-manifest.json). Kod, testy i wykonane skrypty nie zmieniły się po R. Drobne końcowe puste linie w helperze i surowych logach nie wpływają na wynik; nie deklarujemy czystego diff --check dla całego historycznego kandydata.

**Dostawa:** lokalny tag `trial-archive-p4` obejmuje kandydat i ten zapis recenzji/punktu wznowienia. Manifest dostawy wiąże je osobno. Bez push, instalacji, modyfikacji głównego checkoutu i osobistych danych. Powtórzenie po dodaniu zapisów dotyczy kontroli dokumentacji dokładnego indeksu; pełnej regresji nie powtarza się bez zmiany wykonanego kodu. Instrukcja startu/odtworzenia i granica naprawy naprzód pozostają w ARC-Z35.

**Wynik całej próby dla celu głównego:** P0–P4 przeprowadziły rzeczywistą zmianę lokalnej aplikacji przez zgodność, współistnienie, przełączenie i usunięcie mechanizmów przejściowych. Zapisany kontrakt i punkt wznowienia wystarczyły nowym wykonawcom P3 do kontynuowania bez pamięci rozmowy; niezależna recenzja wykrywała luki mimo zielonych testów. Jednocześnie utrzymanie wielu odnośników/statusów i narzędzi dowodowych kosztowało: niespójności nawigacji, błędy przygotowania prób i korekta mapy testów są jawnie zachowane. Nie ma pomiaru oszczędności czasu U ani przyjętych progów kosztu. Dwa podstawowe dokumenty próby nie oznaczały tylko dwóch aktualizowanych plików.

**Pełny DoD próby pozostaje częściowy:** dopasowano zadanie do wpisu obserwowanego repo; nie badano autoryzacji różnych użytkowników ani usuwania danych Git. Nie wykonano pełnego ćwiczenia ARC-11 z odmową/zgodą/wyjściem poza zakres. Nie mierzono aktywnego czasu U i nie odebrano za niego wyglądu ani użyteczności. Zachowane tagi są historią technicznych dostaw, nie fikcyjnymi protokołami odbioru U. Szczegółowe rozliczenie w nadrzędnym docs/PROBA-ZMIANY-ARCHIWIZACJA.md §17.

**Następny krok:** U ocenia konkretny wynik i zamknięcie ograniczonej próby z wynikiem częściowym; A wykorzystuje wnioski przy powrocie do zapisanego E3, następnie E4/E5. Nie rozpoczynamy P5, N4 ani nowej platformy, aby wymusić dodatnie wszystkie kryteria. Właściciel odbioru i oceny kosztu: U; właściciel spójnego przekazania i dalszego E3: A. Model procesu v0.7 bez zmiany, N1–N3/E3 bez domyślnego odbioru.
