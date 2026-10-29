# Niezależny przegląd implementacji P1 — 2026-10-29

Recenzent: R / subagent `p1_implementation_review`. Przegląd kodu i dowodów, nie odbiór U. Baza produktu `c316fb77`, kontrakt przed implementacją `80bcd1e9414a79d350ff86e32d41d9529d8ed025`. Oceniono robocze pliki wymienione w manifeście poniżej. Nie zmieniałem kodu ani testów produktu, nie uruchamiałem pełnej regresji GUI.

## Werdykt w ocenionym stanie

Nie wykazałem błędu wykonawczego w CAS, blokadzie, ochronie archiwum, kolejności zapisu modelu ani ochronie callbacków. Wykazany błąd odtwarzania checkboxów dialogu po odmowie został poprawiony przez A podczas przeglądu; poprawkę i RED odczytałem. R-02 dotycząca dwóch procesów tworzących brakujący plik również została zamknięta testem. Cztery wymagane mutanty są zabite z właściwych przyczyn. **Brak otwartych uwag blokujących w ocenionym kodzie i celowanych dowodach P1.** Do zamknięcia całego DoD wymagane są jeszcze pełna regresja, zachowany commit B1 i instrukcja rollbacku; ich rozliczenie należy do A i nie jest wykazanym błędem implementacji.

## Ustalenia wymagające rozliczenia

**R-01 — błąd P1-08 / DES-VCS-083, poprawiony w ocenionym kodzie.** Po odznaczeniu `alpha` i odmowie zapisu `RepoDialog.save` pokazywał błąd i utrzymywał dialog, ale pozostawiał checkbox false przy `model.repo_names == ['alpha']`. Początkowy test sprawdzał wyłącznie istnienie dialogu, model i komunikat. A dopisał asercję checkboxa: `red-review-dialog.log` wykazuje dokładnie `False is True` (1 failed, 3 passed), następnie odtworzył wszystkie checkboxy z modelu i licznik przed komunikatem. Odczytana poprawka realizuje kontrakt. Końcowy wynik GUI po poprawce należy do regresji prowadzonej przez A.

**R-02 — luka dowodu P1-04, zamknięta podczas przeglądu; nie wykazana wada zapisu.** Test dwóch twórców brakującego pliku korzystał z dwóch migawek i dwóch obiektów Store, lecz w jednym procesie. Osobny proces testowano dla istniejącego pliku i zajętego flock. Kontrakt wymienia dwa procesy oraz także pierwszy zapis nieistniejącego pliku i ponowienie po świeżym odczycie. Zalecane domknięcie: dziecko odczytuje brak pliku, rodzic zapisuje, dziecko odmawia ze starym tokenem, świeży odczyt pozwala zapisać zachowując wcześniejsze dane. Nie wymaga to zmiany API ani twierdzenia o wszystkich przeplotach. Zgłoszono A. A sparametryzował test subprocess dla istniejącego i brakującego pliku: dziecko odczytuje przed zapisem rodzica, odmawia po jego zapisie; świeży odczyt i zapis przez rodzica kończą się sukcesem. Odczytałem poprawkę i niezależnie uruchomiłem oba warianty w końcowym zestawie 49 passed. Ten sterowany harmonogram spełnia P1-04; nie twierdzi, że obejmuje wszystkie przeploty.

## Fakty ustalone z implementacji i prób

- **Schemat:** `load` nie zapisuje; schema_version odrzuca bool i nieobsługiwane wersje. Schemat 2 wymaga sześciu pól kontraktu; generation wymaga nieujemnego int bez bool, flagi bool. Nazwy aktywne są unikalne i pierwszego poziomu, archiwalne ścieżki bezwzględne, znormalizowane i unikalne; rozłączność jest sprawdzana po resolve. Archiwum wymaga trwałej polityki. Nieznane dane JSON przechodzą przez serializowany dodatek; pomijane stare diff_tool/show_folders są jawnie wyłączone w DES-VCS-081.
- **CAS/flock:** stała ścieżka locka, bez unlink, `LOCK_EX | LOCK_NB`; odczyt aktualnego stanu, sprawdzenie revision, ochrona przejścia, generation i replace są w jednej sekcji. Token obejmuje ścieżkę i bajty. Normalne zapisy B1 zwiększają generation, więc zmiana preferencji i powrót do starej wartości nie przywracają starych bajtów. Brak pliku ma token None; po pierwszym zapisie stara migawka nie pasuje. Usunięcie pliku po odczycie też nie pozwala na jego odtworzenie starą migawką.
- **Commit point:** payload i nowa revision powstają przed `os.replace`; przed nim następuje flush/fsync pliku tymczasowego. Błędy sprzątania po replace nie stają się pozorną odmową modelu. Niezależna próba R wstrzyknęła OSError z fsync: bajty pliku i tożsamość model._settings zostały zachowane, tmp posprzątany. Druga próba wykonała rzeczywisty os.close i następnie rzuciła OSError: setter modelu zakończył się sukcesem, motyw i revision zgadzały się z load. Nie jest to dowód odporności na utratę zasilania; kontrakt ją wyklucza.
- **Strażnik:** model sprawdza stary wybór przed adapterem, magazyn ponawia kontrolę na aktualnym stanie pod lockiem. Retired chroni brak usunięcia aktywnych nazw i zmianę faktycznego rootdir; archiwalny wpis nie może stać się aktywny. Zwykły save chroni archiwum, dodatkowe dane, generation i flagi. Activate ustawia true; disable ustawia false wyłącznie ekspozycji i zachowuje politykę. Włączenie/wyłączenie ekspozycji nie osłabia strażnika.
- **Model/UI:** `_persist_settings` przypisuje stan dopiero po zwrocie save i używa zwróconej revision. Obsługiwane cztery mutacje przechodzą tą drogą. Produkcyjne ui/main przekazuje rzeczywiste store.save, nie atrapę zwracającą None. Kontrolki motywu/widoku i wysokość są odtwarzane po SettingsError. R-01 zamyka analogiczną lukę checkboxów.
- **Callbacki:** `_run.done`, `_status_read`, `_report` oraz callback porównania weryfikują tożsamość obiektu RepoView. Opóźnione zakończenie nie uruchamia on_success ani odświeżenia nowego obiektu o tej samej nazwie. Test `_run` korzysta z ManualWorker i sterowanej kolejności; test callbacka porównania wywołuje zarejestrowany callback ze starym obiektem. To dowodzi tych granic, nie anulowania już rozpoczętego procesu Git, czego P1 nie wymaga.
- **Rollback:** check_release.py produkuje fixture bez użycia Settings.to_dict, zachowuje migrację i receipts, sprawdza wzrost generation i odrzucenie starego usuwania. Niezależne uruchomienie R dało compatible=true, wszystkie pola zachowane, odmowa bez zmiany bajtów. b0-rejected.json wskazuje utratę schema_version, flag, archiwum, migration i receipts oraz brak odmowy starego usuwania. Jest to poprawny dowód różnicy wobec B0, a nie dowód współpracy z jeszcze nieistniejącym P2.

## Ocena TDD i czułości

`red.log` zawiera 36 failed, 1 passed; nie wszystkie 36 to zachowaniowe RED. Cztery przypadki chronionych nowych pól kończą się TypeError z dataclasses.replace (brak pól), aktywacja brakiem metody, token modelu brakiem revision. Nie liczę tych sześciu jako dowodu wyroczni zachowania. Pozostałe RED obejmują rzeczywistą utratę metadanych, brak migracji schematu, zaakceptowanie niedozwolonych danych lub starej migawki, złamanie blokady, zmianę pamięci przed odmową oraz KeyError/niedozwoloną kontynuację callbacka. Test replace failure przechodził już na B0 — to zachowana regresja, nie nowa własność.

`red-ui.log` wykazuje cztery nieprzechwycone SettingsError z obsługi UI po wdrożeniu transakcji modelu. To sensowny RED granicy błędu, choć nie asercja końcowej geometrii. `red-review-dialog.log` jest osobnym, mocnym RED brakującego przywrócenia wyboru. Test sprawdzający chronione delete_retired=False przy niepustym archiwum może odmówić już na walidacji schematu; dlatego sam w sobie nie izoluje ochrony przejścia. Należy oprzeć dowód czułości strażnika na stanie bez archiwum lub usuwaniu aktywnego wpisu, gdzie schemat pozostaje poprawny. Odczytałem run_mutations.py, mutations/results.json i wszystkie cztery logi. Kopie izolowane zmieniają dokładnie jedną oczekiwaną instrukcję; SHA oryginałów zgadzają się z ocenionym core/settings.py i app/model.py. Pominięcie revision jest wykryte przez DID NOT RAISE po zmianie samych bajtów bez generation; pominięcie strażnika przez DID NOT RAISE po usunięciu aktywnego wpisu (poprawny schemat); utrata archiwum przez asercję archived_repos dla trzech preferencji; pamięć przed save przez asercję niezmienności dla czterech mutacji modelu. Cztery mutanty mają exit 1 z właściwych przyczyn, bez błędu importu/kolekcji. Nie uruchamiałem ich ponownie: odczytane logi i skrypt są wystarczające do oceny wskazanych powodów porażki.

## Wykonane przez R

Polecenie (z worktree):

```text
PYTHONPATH=packages/vcs_lite/src:packages/vcs_lite/tests /Users/michal/PycharmProjects/iso-model-state/.venv/bin/python -m pytest -q -c packages/vcs_lite/pyproject.toml packages/vcs_lite/tests/core/test_archive_compatibility.py packages/vcs_lite/tests/app/test_archive_model.py
```

Pierwszy przebieg 47 passed; po dołożeniu przez A testu zmiany bajtów bez zmiany generation drugi przebieg 48 passed (0.28 s); po uzupełnieniu subprocess końcowy przebieg 49 passed (0.30 s). `git diff --check` nie zgłosił błędów. Dodatkowe próby fsync/close opisane powyżej używały wyłącznie TemporaryDirectory oraz unittest.mock.patch, bez danych osobistych. Nie uruchamiałem pełnej regresji GUI. Odczytałem też istniejący green-targeted.log (98 passed); odróżniam ten odczyt od własnego wykonania.

## Granice i pozostałe warunki wydania

Ochrona obejmuje współpracujące B1 na lokalnym FS macOS. B0 i edytory ignorujące lock pozostają poza nią; B0 musi być zakończone przed pierwszym zapisem schematu 2, także zapisem zwykłej preferencji. Brak fsync katalogu nie jest tutaj blokerem, ponieważ kontrakt nie obiecuje odporności na utratę zasilania. Nie dowiedziono P2/P3/P4, backfillu, poleceń archive/restore ani użyteczności pełnej próby. Rekomendacja wydania wymaga odrębnego rozliczenia pełnej regresji, zachowania konkretnego commitu B1 i instrukcji użycia/rollbacku. R-01 i R-02 są rozliczone w powyższej ocenie; pełna regresja obejmie także końcowy test GUI R-01. Przegląd nie daje odbioru U.

## SHA-256 ocenionych plików

Ścieżki względem packages/vcs_lite; manifest identyfikuje ocenioną migawkę, a nie przyszłe zmiany wykonywane równolegle przez A.

| Plik | SHA-256 |
|---|---|
| `src/vcs_lite/core/settings.py` | `ccbff2eb0b5de12f6205369bb23935c791062f9198a3ba72c70bfaea87dade55` |
| `src/vcs_lite/app/model.py` | `a96f0551c6bc19cffade26865c890f60985c5dc97540e3cea31917f34541563e` |
| `src/vcs_lite/ui/main_window.py` | `caf2d0434633cbc4fe81d36436d1f72a9c5dcda1c9458466906255a2810c9448` |
| `src/vcs_lite/ui/settings_dialog.py` | `416fe6bb9f3f14824fe2d7f7d155f39279d7e9bd0d0de1fe3ab90e079cd3fedd` |
| `tests/core/test_settings.py` | `3bd404cd491372e850be473bdbcce60cbbc1d8b932283c8176ee472186c2f6fd` |
| `tests/core/test_archive_compatibility.py` | `02db301b7c437132ee9f6085c17b853c2c35b44bf50453b64145cfa2ec9f8967` |
| `tests/app/test_archive_model.py` | `7fb839114eb6912932a77be9c1849abe53f4a5193c0ec728aee4fc9ab29a992a` |
| `tests/ui/test_archive_errors.py` | `a051af3e377d2cf757f40363642fd7fa7ea5982af24cd93ccdd69c66250404ed` |
| `docs/PROBA-ARCHIWIZACJI.md` | `ce06679ab403d9d29df6db26bf5c1e546b2fad0343b482b19b09360d8cb33bf3` |
| `docs/SPEC.md` | `4fdf2bdc4fade20d30d39adb05f156d610ef6dfecfa866c1424072bdac84f401` |
| `docs/DESIGN.md` | `f68dd2aa4ab18bc8d609235b053c4e43fd1bf8742aa45c1a09c6b363ed59a291` |
| `docs/evidence/archive-trial/p1/contract-review.md` | `ea0192f01a968621f304d535e024ba1980cfce36c801d40e208f33ce9b2bcaeb` |
| `docs/evidence/archive-trial/p1/check_release.py` | `9c6191c75b8f373a130f0c57dbf615e4aaaa11468c988b2c8233d7fd24604650` |
| `docs/evidence/archive-trial/p1/run_mutations.py` | `1442a69c584cc57072d8e9f3b3da397afb1e0c14623181ebf24addc466cf5090` |
| `docs/evidence/archive-trial/p1/mutations/results.json` | `9e239981a7788afcc37fbf1a13ab92f0768b093aea5d4312d98e79b2832cdaf1` |

## Aneks R — instrukcja uruchomienia i rollbacku

2026-10-29: odczytano sekcję „Uruchomienie B1 i granica rollbacku” (punkty 1–6), bez ponownej regresji. Ocena: instrukcja spełnia granicę P1; brak nowej uwagi blokującej.

- B0 trzeba zakończyć przed pierwszym zapisem B1, wprost także przed zmianą motywu. To właściwa granica pierwszego schematu 2, a nie późniejszej aktywacji polityki. B0 jest jawnie wykluczone jako kandydat rollbacku; stary backup również nie stanowi automatycznego rollbacku bieżących danych.
- Kandydatem jest oznaczony kod B1 wraz z bieżącymi danymi, po sprawdzeniu identyfikacji i próbie na kopii. Wyłączenie ekspozycji zachowuje delete_retired i archiwum. Nie wolno traktować tego jako cofnięcia polityki.
- Wynik check_release jest poprawnie ograniczony do konkretnego niezależnego fixture, z rozróżnieniem odmowy kandydata i błędu wykonania. Polecenie używa jawnego PYTHONPATH, a UI jawnego testowego pliku. Instrukcja wymaga ponownej oceny, jeśli P2 zmieni schemat lub znaczenie pól; nie obiecuje zgodności z przyszłym P2.
- Tag trial-archive-b1 jest opisany jako krok po weryfikacji. Ten aneks nie potwierdza jeszcze jego utworzenia, commitu ani końcowego wyniku pełnej regresji. Manifest pierwotnej oceny pozostaje bez zmian.

Doprecyzowanie interpretacyjne na P2: check_release.py sam tworzy fixture w TemporaryDirectory, więc jego kod 0 nie zastępuje wspomnianej w punkcie 2 osobnej kontroli kopii rzeczywistych danych P2. Obecne brzmienie „dokładnie tej próby zgodności” prawidłowo ogranicza wynik; nie jest to bloker P1.

SHA-256 dokumentu instrukcji przy tym odczycie: `ce06679ab403d9d29df6db26bf5c1e546b2fad0343b482b19b09360d8cb33bf3` (docs/PROBA-ARCHIWIZACJI.md). Jest to dodatkowa migawka dokumentacji, nie aktualizacja wcześniejszego manifestu źródeł/testów.
