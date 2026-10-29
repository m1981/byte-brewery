# Aneks niezależnego R — zamknięcie korekt P3

Data: 2026-10-29. Dotyczy końcowego commita **1193e5d4fb6674a1c539d43bb1fc3ec7907b21a9**. Pierwszy raport `REVIEW.md` dla a609528 pozostaje niezmieniony; niniejszy aneks nie nadaje jego wyniku późniejszym poprawkom.

**Werdykt: R1 i R2 zamknięte po niezależnym sprawdzeniu; brak otwartych blokerów do technicznego domknięcia P3.** Rozliczona również uwaga o odtwarzaniu mutantów. Można zachować lokalną dostawę/tag P3 i przejść do osobnego określenia kontraktu P4. Nie jest to odbiór U, wykonanie P4 ani odbiór całej próby.

## Identyfikacja i zakres

Root początkowo wskazał `db3d4955b3629ade77179977a30164b666071174`, następnie skorygował końcową identyfikację na 1193e5d. Sprawdziłem oba zamknięte commity przez osobne eksporty Git w `/tmp/p3-independent-review/recheck/`. Diff db3d495→1193e5d usuwa wyłącznie dwa pliki notatek poprzedniego fixture z `final-data/{pilot,control}/notes/e62d36…md`. **Nie zmienia kodu, testów, rejestru ani manifestu.** Porównałem pełne 117-elementowe wiązanie kodu/testów/skryptów/config obu eksportów; jest identyczne. Usunięcie obcych plików przywraca dokładną zgodność final-data z nowym fixture. Nie jest nową rundą zmiany implementacji.

W korekcie względem a609528 zmieniły się pomocnik procedury, jego testy i dowody/dokumentacja. Żaden plik `src/` nie uległ zmianie. Sprawdziłem wspólną walidację `read_intents`, jej użycie przed rozliczaniem oraz przy ocenie i granice przechwytywania błędów. Nie zastosowano szerokiego `except Exception`.

## Zamknięcie ustaleń

| Ustalenie | Niezależny dowód po korekcie | Wynik |
|---|---|---|
| R1: brak partial po niekompletnym dzienniku | Oryginalna reprodukcja R na końcowym eksporcie: brak `legacy.revision` w kontroli daje raport `ready=false`, gotowego pilota, niegotową kontrolę i `failures.control`. Po przywróceniu rekordu retry daje pass bez zmiany bajtów pilota. | Zamknięte. |
| R2: końcowy zamiar bez decyzji odświeżenia uzyskuje nowy pass | Oryginalna reprodukcja R: po usunięciu `stale_new.refresh_decision` stary dowód jest nieaktualny, a nowa ocena również odmawia. Testy autora sprawdzają dodatkowo pusty/biały tekst i bool; switch nie zmienia danych w tej sytuacji. | Zamknięte. |
| Nadpisywanie historycznych logów mutantów | Rejestr podaje komendę utworzenia kopii pakietu i ostrzega o zapisie obok skryptu. Wykonałem tę metodę na własnej kopii; oba mutanty wykryte, repo i dowody dostawy nienaruszone. | Zamknięte. |

## Kontrole wykonane teraz

- **44 passed w 2,78 s**: wszystkie testy procedury P3 wraz z nowymi przypadkami i traceability, na eksporcie db3d495. Ich zastosowanie do 1193e5d wynika ze sprawdzonej tożsamości wszystkich 117 plików, nie z samej bliskości commitów. Log: `recheck/candidate-tests.log`.
- **2 passed w 0,24 s**: obie własne reprodukcje pierwszego R, uruchomione bezpośrednio z procedurą eksportu 1193e5d. Zmieniono wyłącznie ścieżkę importu materiału, nie wyrocznie. `recheck/review_cases.py`, `recheck/reproductions.log`.
- **6 dodatkowych błędnych rekordów**: bool zamiast revision, lista zamiast resolution, null ID, obiekt zamiast action, biała path, lista zamiast revision nowego zamiaru. Każdy dał partial z ukończonym pilotem; po naprawie retry osiągnął pass i zachował bajty pilota.
- **10 kontrolowanych awarii** przed każdym kolejnym zapisem dziennika: partial, następnie poprawny retry, dokładnie 4 receipts na kohortę. To ponowne wykonanie na poprawionym walidatorze; sprawdza także stan z utrwaloną decyzją odświeżenia przed końcowym rozstrzygnięciem. `recheck/verify.py`, `recheck/verification.json`.
- **Dwa mutanty ponownie wykryte właściwymi asercjami** na poprawionym kodzie. Hashe mutantów zgodne z nowym manifestem: ignore-catalog `4bf861a6…`; trust-stale-pass `6a6f7cb0…`. `recheck/mutants.log` i logi w osobnej `recheck/mutant-copy/`.

Pierwsza próba połączenia testów z różnych korzeni zatrzymała kolekcję przez niedostępny katalog systemowy `/tmp/codex-daemon-501`. Następna próba własnego importu użyła aliasu `/tmp` przy rozwiązywanym przez procedurę `/private/tmp`, co przerwało obliczanie relatywnych ścieżek fingerprintu. Zachowano oba logi (`initial-collection-error.log`, `path-alias-error.log`); uruchomienie rozdzielono i zastosowano kanoniczną ścieżkę eksportu. Nie zmieniano kandydata ani asercji, a tych nieudanych konfiguracji uruchomienia nie zaliczono jako RED/GREEN poprawek. Ostateczne dwie reprodukcje przechodzą na wskazanym wyżej materiale.

## Dowody i aktualność

Samodzielnie porównałem **117/117 hashy kodu/testów/skryptów/config oraz 43/43 hashy dowodów/dokumentów** nowego manifestu z eksportem 1193e5d. Wszystkie są zgodne. Nowy ready-final ma ten sam fingerprint co manifest i bieżący kod. Zachowany eksport nowej pełnej regresji zawiera dokładnie te same 117 plików. `final-data` ma ten sam zbiór plików i te same bajty co rzeczywiste końcowe fixture obu kohort (pomijając techniczne pliki blokady magazynu). Nie ma pozostałości poprzednich notatek.

Ponownie wykonałem read-only `applicable` na nowych wskazanych fixture: **true**. Ten sam walidator odrzuca dawny raport a609528 dla dawnych danych ze względu na zmieniony kod. Dla nowej dostawy manifest jawnie rozróżnia nowe dowody od historycznych; pierwszy raport R i stara regresja nie udają recenzji poprawionego kodu.

Przeczytałem nowy pełny log **807 passed w 88,79 s, exit 0, bez skip** i sprawdziłem tożsamość eksportu, z którego pochodzi. Jest to wykonanie autora po korekcie, potwierdzone identyfikacją materiału; **nie deklaruję niezależnego ponowienia wszystkich 807 testów**. Zakres własnych ponowień powyżej odpowiada zmianie procedury, a źródła aplikacji pozostały niezmienione. Dotychczasowych 800 testów R ani wcześniejszego UI nie przypisuję jako nowych wykonań poprawionego kandydata.

Pełna lista i SHA-256 materiału: `annex-material-sha256.json`; hashe aneksu, nowych skryptów i wyników: `annex-output-sha256.json`. Repo produktu pozostawiono czyste; istniejące fixture i oryginalny checkout były tylko odczytywane. Bez instalacji, sieci/push, osobistych danych, P4 i nowych agentów.

## Przekazanie

Punkt wznowienia jest użyteczny: zapisuje rozliczenie jednej rundy R, nowy komplet dowodów, tożsamość regresji i następny krok root/R przed tagiem. Po utrwaleniu niniejszego werdyktu następny wykonawca ma z plików podstawę do przygotowania kontraktu P4 oraz ponownego określenia zgodności/rollbacku po usunięciu przejściowych elementów. Nie potrzebuje historii rozmowy do rozpoznania granic upoważnienia.

Nie zmieniam pozostałych granic pierwszego raportu: testowe kohorty i cztery znane zamiary, brak globalnej transakcji, wymagane zatrzymanie innych zapisów przy snapshotcie, brak obietnicy wykrycia nieznanych operacji i brak GUI B1/odbioru wyglądu. Techniczny wynik P3 pozostaje odrębny od oceny użyteczności, kosztu pracy U i odbioru całej próby.
