# Niezależny przegląd implementacji P4

R: p4_reviewer, 2026-10-29. Przedmiot: **7e2c1fd0030d5e696846641fcbb0dd257001d2f7**, specyfikacja e6c39ae, baza trial-archive-p3 / 200e271. Przegląd zamkniętego commita, nie ruchomego kandydata. Produkt pozostał czysty i niezmieniony. Kryteria/plan R zapisano przed implementacją; kontrakt oceniono osobno.

## Werdykt

**Brak otwartych blokerów technicznych P4.** Implementacja spełnia P4-01–06 w granicach lokalnej próby. Można zamknąć dostawę techniczną po zapisaniu tego R i poniższej jawnej korekty ewidencji. Nie jest to odbiór całej próby przez U, potwierdzenie niskiego kosztu procesu ani odbiór wizualny.

### R-P4-D1 — drobna korekta mapy testów, bez zmiany kodu

Mapa kandydata podaje 14 zmienionych i 652 niezmienione funkcje. Niezależne porównanie pełnego AST funkcji test_* w plikach test_*.py (wraz z dekoratorami) daje **20 usuniętych, 17 dodanych, 16 zmienionych i 650 niezmienionych**. Pominięto dwie zmiany parametrów w test_archive_compatibility.py:

- test_req_vcs_047_invalid_state_is_rejected_without_rewriting: nieobsługiwany format 3 zastąpiono 4, ponieważ 3 jest teraz obsługiwany;
- test_req_vcs_049_preferences_cannot_change_protected_metadata: usunięto parametry wycofanych pól dataclass delete_retired/archive_enabled. Ochrona archiwum, root i extra_json pozostaje; zakazane flagi w zapisanym schemacie 3 sprawdza osobny test końcowy.

Obie zmiany są zgodne z kontraktem. Uwaga nie podważa zachowanych wymagań ani wyniku regresji; dotyczy twierdzenia o kompletnej mapie zmian. Root przyjął zapis test-transition-audit.json jako jawny aneks dostawy, przy zachowaniu historycznej mapy/manifestu 7e2c1fd bez przepisywania ich hashy. Nie jest potrzebna zmiana produktu ani powtórka 800 testów.

## Wykonana weryfikacja

| Kontrola R | Wynik i zakres |
|---|---|
| Własne review_cases.py | **102 odmowy** z kontrolą identycznych bajtów; uszkodzone 2/3, brakujące/osierocone tożsamości, złe receipts, dawne flagi, legacy forget, stale, held flock, awaria rzeczywistego os.replace dla 1/2/3. Ponadto poprawny import/dodanie/restart, historyczny receipt po restore i rzeczywiste moduły B1/P3 fresh/stale. Passed. |
| Bieżące core/model/trace | **115 passed / 1,19 s**; obejmują import, komendy, CAS, wieloprocesowy lock, błędy zapisu, callbacki modelu, notatki i traceability. |
| Bieżące UI | **24 passed / 2,65 s** na sesji graficznej; final UI, archive dialog, błędy i settings dialog. Pierwsze uruchomienie sandbox abort 134 przy Tk; zachowane jako ograniczenie środowiska, nie pass ani usterka produktu. |
| Odtworzenie run_trial na nowym katalogu | Passed: historyczny P3 tworzy nowe pilot/control i gate; import P4, zachowanie danych/receipts/notatek, B1/P3 fresh/stale odmawiają, B0 na kopii wykazuje utratę danych; GUI/restart pilot/control/new. Użyto skryptu kandydata, niezależne uruchomienie R. |
| Czułość | Oba mutanty uruchomione ponownie w kopiach: usunięty guard oraz dopuszczony brak katalogu wykryte DID NOT RAISE, bez błędu przygotowania. |
| Tożsamość dostawy | Niezależnie przeliczono **118** plików kodu/testów/config/skryptów, **5** dokumentów i **41** dowodów; zgodne z Git 7e2c1fd i manifestem. Komplet 118 odpowiada zachowanemu eksportowi dokładnego indeksu, execution-binding oraz rzeczywistemu zbiorowi plików. |
| Tożsamość wejścia/wyjścia | P3 gate ready/bindings_ok; jego hashe kodu zgodne z niezmiennym trial-archive-p3, hashe danych wejściowych z input i result, końcowe JSON/notatki/intents z final-data i raportem. |
| Pełna regresja autora | Zweryfikowano log **800 passed / 83,56 s, bez skip** i tożsamość materiału; R nie powtarzał całych 800 testów. |
| Testy historyczne | Odczytano rzeczywisty diff oraz mapę sprzed kodu. Usunięte funkcje dotyczą wycofanych etapów/flag lub zastąpionej reguły; wspólne invariants pozostały w bieżących testach. 44 historyczne testy P3 autora są jawnie oddzielone od P4. |

Skrypt check_evidence.py porównuje pełny AST i jawnie raportuje R-P4-D1. Podczas przygotowania samego audytu R skorygowano prefiks pakietu dla hashy historycznego gate i wyłączono pomocnik traceability.py::test_id z liczenia testów. Były to poprawki narzędzia recenzji, nie znalezione usterki produktu. Ostateczny przebieg obu skryptów R zakończył się kodem 0.

## Ocena kryteriów R4

- **R4-01:** aktywne prepare/enable/disable/activate/migrate_batch i warunkowy forget usunięte. Flagi pozostały tylko jako zakazane/historyczne pola parsera; jawna odmowa starego wejścia i możliwość dodawania zachowane.
- **R4-02–03:** brak pliku i legacy uzyskują kompletny schemat 3; load bez zapisu, jawny start/import oraz restart bez powtórnego zapisu. Niegotowe2/błędne3 odmawiają. P3→P4 zachowuje wpisy, tożsamości, receipts, rozszerzenia i notatki. Zmiana schema/generation i usunięcie flag są jawne.
- **R4-04–05:** stare wejścia/klienci i nowe polecenia ze stale migawką nie gubią wpisów. Nie zmieniono semantyki retry po restore ani konfliktu ID. Awaria i lock/CAS zachowują dane; model/UI sprawdzone wybranymi testami. Rootdir/tożsamość i retarget aliasów pozostają chronione.
- **R4-06:** realne B1/P3 odmawiają formatu3; B0 nie jest zabezpieczone numerem schematu i pozostaje wyłączone proceduralnie. Instrukcja zatrzymuje zapisujące instancje przed końcowym gate/importem. Po granicy brak deklarowanego downgrade; zachowanie bieżących danych i naprawa naprzód są jawne. Dowód dotyczy historycznych magazynów, nie ich GUI.
- **R4-07:** spec przed kodem, behawioralny RED, kontrola czułości i zgodny materiał regresji potwierdzone. Historyczne testy nie zostały przypisane nowej wersji. R-P4-D1 wymaga tylko aneksu ewidencji.
- **R4-08:** punkt wejścia produktu uczciwie pokazuje kandydata i oczekiwanie R, końcowy punkt wznowienia prowadzi do dostawy i powrotu do E3–E5. Odczytany nadrzędny §17 przedstawia kandydata 7e2c1fd, poprawnie rozróżnia własną kontrolę root od R i nie nadaje odbioru U. Dopisanie finalnego wyniku R/tagu należy do zamknięcia dostawy przez root; brak tego przed recenzją jest prawidłowy. Nie dodano nowej platformy.

## Granice wyniku

To jedna lokalna próba z syntetycznymi danymi. Import atomowy dotyczy pojedynczego JSON, nie obu kohort łącznie. Runtime nie potwierdza zewnętrznego dziennika P3; taki dowód należy do procedury. Przeniesienie bajtów fixture o bezwzględnych ścieżkach nie jest odtworzeniem instalacji; niezależne odtworzenie wykorzystało nowe fixture. Nie sprawdzano ochrony przed dowolnym ręcznym B0, nowej maszyny, pracy U ani akceptacji wyglądu.

## Mały zestaw do zachowania w review/

1. REVIEW-7e2c1fd.md
2. review_cases.py
3. check_evidence.py
4. test-transition-audit.json
5. negative-cases.log
6. evidence-check.log
7. selected-tests.log
8. selected-ui.log (abort sandbox)
9. selected-ui-desktop.log
10. reproduced-trial.log
11. mutants-run.log

Pozostały katalog reproduced-trial/ (eksport historyczny i nowe fixture) oraz kopie mutantów nie wymagają kopiowania do produktu. Ich odtworzenie zapewniają istniejące skrypty kandydata. Kryteria/kontrakt R już mają wcześniejszy zapis; niniejszy raport zamyka tylko wskazaną implementację.
