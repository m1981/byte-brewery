# Niezależny przegląd P3 — kandydat a609528

Data: 2026-10-29. R: `p3_independent_reviewer`, kontekst odtworzony z plików, bez rozmowy wykonawcy. Repo: `/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial`. Badany commit: `a6095281865efc8eae83ef15e6aef8589832b05a`; diff od specyfikacji `e8f03d23b734dfc6bbca67bca48f132207427a84`.

## Werdykt

**Przebieg P3 na zadeklarowanych danych został niezależnie odtworzony poprawnie, ale rekomenduję wstrzymać techniczne domknięcie P3/P4 do rozliczenia R1.** Jest to lokalna, naprawialna wada raportowania błędnego dziennika w procedurze próby, nie wykazana utrata danych ani regresja aplikacji. R2 jest nieblokującym wzmocnieniem kontroli dowodu. Nie wymagają nowego systemu kolejek, produkcyjnego CLI ani zmian schematu produktu.

Punkt wejścia, rejestr i manifest wystarczają do przejęcia pracy bez rozmowy. Następny wykonawca może najpierw rozliczyć przegląd, zachować dostawę P3/tag, a dopiero potem określić kontrakt P4, usunąć zbędny stary kod/flagę, utrzymać odpowiedź kompatybilności starego wejścia i ponownie określić rollback. **P4 nie jest jeszcze gotową specyfikacją do bezpośredniego kodowania** — pliki jasno nakazują tę specyfikację dopiero przygotować. Nie ma podstaw do odbioru U ani twierdzeń o oszczędności pracy człowieka.

## Odtworzony zamiar i zakres

Próba dotyczy zastąpienia zapominania wpisu obserwowanego repo archiwizacją/przywracaniem, także dla nieobecnego katalogu. Nie jest to usuwanie plików Git ani ratowanie historycznie utraconych notatek. `delete_retired` jest trwałą granicą polityki, odrębną od ekspozycji. P3 ma przełączyć pilot/control, dokończyć katalog tożsamości (również dodatki B1 poza pierwotnym pending), rozliczyć cztery znane zamiary na kohortę, zachować notatki i wcześniejsze skutki oraz związać dowód z aktualnym kodem/danymi/konfiguracją. B1/P2 mają pozostać zachowane; B0 jest niedopuszczalnym rollbackiem. P3 nie usuwa flag i starego wejścia.

Źródła kryteriów: PROMPT-STARTOWY → PROBA-ARCHIWIZACJI (kontrakt P3-01–06, DoD, zapis przed kodem i końcowe przekazanie), WSPOLPRACA, SPEC REQ-VCS-054–056/VER-VCS-028, DESIGN DES-VCS-087–088, ACCEPTANCE AT-VCS-079–081, TRACE; nadrzędny `docs/PROBA-ZMIANY-ARCHIWIZACJA.md`, szczególnie rozdziały 4–5, 9–10 i 16. Stare punkty wznowienia są oznaczone historycznie i nie zmieniły interpretacji zakresu.

## Ustalenia z reprodukcjami

### R1 — średnia; do rozliczenia przed zamknięciem P3-03

`docs/evidence/archive-trial/p3/procedure.py:153–163, 194–220`: `settle` sprawdza tylko zbiór czterech nazw, po czym bez walidacji odczytuje wymagane pola. `switch` nie przechwytuje `KeyError`/`TypeError`/`AttributeError` z niepoprawnej struktury dziennika. Własna próba usuwa wyłącznie `legacy.revision` z **kontrolnej** kohorty przed przełączeniem. Pilot kończy się prawidłowo, kontrola otrzymuje pełny katalog i włączoną ekspozycję, po czym `switch` wyrzuca `KeyError: 'revision'` i nie zwraca raportu częściowego. Osobno wykonany `assess` pokazuje pilot ready/control not ready, więc informacja istnieje, ale podstawowa procedura jej nie dostarcza.

Oczekiwanie: P3-03 oraz DES-VCS-087 mówią o błędzie zatrzymującym kohortę i raporcie stanu każdej kohorty. Wadliwy JSON już jest obsługiwany jako częściowy wynik (`ValueError`), lecz równie niepoprawny, składniowo poprawny JSON nie jest. To nie próba odporności na złośliwego edytora ani oczekiwanie transakcji obu plików; chodzi o spójne zakończenie procedury na lokalnym niekompletnym wejściu, po częściowych skutkach.

Reprodukcja: `review_cases.py::test_r1_invalid_known_intent_returns_partial_report_and_can_resume`, log `negative-cases.log`; dodatkowo pełny stan po wyjątku w `probe-results.json`, pole `invalid_journal_switch`.

Rekomendacja: walidować potrzebną strukturę listy zamiarów i tłumaczyć błąd wejścia na znany błąd procedury, aby `switch` zwrócił `ready=false`, `failures.control` i stan obu kohort. Nie maskować dowolnych błędów programu szerokim `except Exception`. Test ma także naprawić brakujące pole, ponowić, potwierdzić końcowy pass i brak zmiany bajtów ukończonego pilota. Właściciel: wykonawca/root; wyzwalacz: runda korekt R.

### R2 — niska; nieblokujące wzmocnienie sprawdzania rozstrzygnięć

`procedure.py:104–114, 159–160, 181–190`: po prawidłowym przełączeniu usunięcie `stale_new.refresh_decision` unieważnia stary raport (poprawnie), lecz świeży `assess` nadal daje `ready=true`. Tymczasem `settle` odmawia receipt bez tej decyzji, jeśli rozstrzygnięcie jeszcze nie jest oznaczone jako końcowe. Terminalny ciąg `refused_then_refreshed` omija więc walidację materialnego zapisu decyzji.

Reprodukcja: `review_cases.py::test_r2_missing_refresh_evidence_should_not_get_a_new_pass`; w `probe-results.json` pole `resolved_without_refresh_decision_ready=true`. Druga asercja RED jest propozycją wzmocnienia, nie próbą przemianowania obecnego kontraktu na nowy wymóg uwierzytelniania historii. Oryginalny kandydat oraz niezależny przebieg mają poprawną decyzję odświeżenia, dlatego ustalenie nie falsyfikuje ich wykonania.

Rekomendacja: dla końcowego `stale_new` wymagać istniejącego zapisu świadomego odświeżenia i spójnych wymaganych pól. Analogicznie można wąsko walidować pola potrzebne do sprawdzalnego rozstrzygnięcia pozostałych trzech znanych zamiarów. Nie rozszerzać do odkrywania nieznanych procesów. Właściciel: wykonawca/root, razem z rozliczeniem R1 lub jawnie odroczyć.

### Uwaga odtworzeniowa — bez blokady

`run_mutants.py` zapisuje logi i `mutants.json` obok skryptu. Komenda kopiowana z rejestru w oryginalnym checkoutcie zmieni historyczne dowody (np. ścieżki pytest) i ich hashe. Przegląd uruchomił mutanty z eksportu w `/tmp`, nie z repo kandydata. Warto dopisać tę instrukcję do odtwarzania; nie zmienia to poprawności zachowanych mutantów ani procedury `run_trial.py`, która zapisuje do wskazanego nowego katalogu.

## Wyniki według kontraktu

| Kryterium | Niezależna ocena |
|---|---|
| P3-01 | Spełnione dla badanych fixture. `run_trial` odtworzony; start/partial/final, pełny katalog z new-from-b1, zachowanie notatek i wcześniejszych receipts. Test wykrycia dodatku po pustym pending przeszedł. |
| P3-02 | Spełnione w rzeczywiście wykonanym harmonogramie. Dwie odmowy legacy, replay beta, retry archive-alpha pozostawiający alpha active, jawna decyzja odświeżenia przed nowym skutkiem ghost. R2 ogranicza siłę samego walidatora końcowych rozstrzygnięć. |
| P3-03 | Typowe przerwanie i I/O poprawne; własne 10 awarii przed publikacją każdego kolejnego zapisu dziennika dało częściowy wynik, a retry zawsze 4 receipts/kohortę i pass. R1 ujawnia brak raportu dla niekompletnego dziennika po częściowych skutkach. |
| P3-04 | Zadeklarowane negatywne przypadki i mutanty przechodzą; stare dowody odrzucone po preferencji, notatce, otwarciu zamiaru i zmianie kodu. Oryginalny ready-final nadal applicable. Nie jest to gwarancja atomowego snapshotu przy aktywnych obcych zapisach; ta granica jest jawna. |
| P3-05 | Odtworzone z realnym Tk i composition root na nowych kopiach obu kohort; archive/restore i legacy refusal działają, notatki zachowane. Zgodność faktycznego modułu B1 na P3 po disable i odrzucenie B0 ponownie wykonane. Bez twierdzenia o GUI B1/odbiorze wyglądu. |
| P3-06 | Materiał kompletny i tożsamy, przekazanie z plików możliwe. Brak ukrytej potrzeby pytań o zgodę lub implementację. Do finalnej dostawy brakuje rozliczenia R1 oraz commita/tagu po R. |

## Wykonane kontrole i tożsamość materiału

- Worktree był czysty na początku i po wykonaniu prób własnych. Przy finalnym spisywaniu manifestu pojawiły się równoległe korekty wykonawcy w rejestrze, TRACE, procedure.py, testach i logach red-review/green-review. Nie są przedmiotem tego przeglądu: identyfikacja materiału R pochodzi bezpośrednio z zamkniętego commita a609528, a pełna regresja z jego wcześniejszego osobnego eksportu. R nie zmienił produktu, istniejących fixture, historycznych dowodów ani oryginalnego checkoutu. Wyjścia własne wyłącznie `/tmp` lub systemowe katalogi tymczasowe pytest. GUI uruchomione przez narzędziową eskalację; bez instalacji, sieci/push i osobistych ustawień.
- 37 testów P3 core/traceability: passed, 1,80 s (`core-tests.log`).
- `run_trial.py /tmp/p3-independent-review/reproduced`: exit 0, obie kohorty/UI/B1/B0. Komenda korzystała z kodu kandydata i jawnych nowych settings. Wyniki w `reproduced/`, log `reproduce.log`.
- Dwa mutanty ponownie wykryte właściwymi asercjami, exit 1 każdego uruchomienia pytest; skrypt mutantów exit 0. Kod mutantów tylko w kopiach tymczasowych. `mutants.log` i kopia `candidate/packages/vcs_lite/docs/evidence/archive-trial/p3/mutants.json`.
- Własne próby: zmiana notatki i ponowne otwarcie zamiaru unieważniają dawny dowód; 10 przerwań dziennika poprawnie wznawianych; R1/R2 powtórzone osobnymi testami. Logi `probe.log`, `negative-cases.log`; surowy wynik `probe-results.json`.
- Manifest kandydata: **117/117** hashy kodu/testów/skryptów/konfiguracji zgodnych; **37/37** hashy dowodów/dokumentów zgodnych. Fingerprint `ready-final` = fingerprint manifestu = aktualne pliki; zachowany eksport indeksu pełnej regresji zawiera te same 117 plików. Kopie `final-data` są bajtowo identyczne z oryginalnymi fixture. `procedure.applicable` dla oryginalnego raportu zwraca true przy odczycie R.
- Tagi niezmienione: B1 `5dafd1eec8d2aeb3f774917dba4a62391bd37a3c`, P2 `ea81d9c76509cd4131016c8b93ef1f9efa494b74`. Diff od specyfikacji nie zmienia `src/`; nowa logika jest pomocnikiem w katalogu dowodów.
- Lista/hash badanego materiału zostaje zapisana w `review-material-sha256.json`, własnych raportów/skryptów/logów w `review-output-sha256.json`. Historia RED i pierwszej nieudanej regresji pozostaje jawna; nowym harmonogramom bez osobnego RED nie przypisano fikcyjnego RED.

Pełna niezależna regresja świeżego eksportu commita: **800 passed w 87,83 s, exit 0, bez skip** (`full-tests.log`). Eksport wykonano `git archive a6095281865efc8eae83ef15e6aef8589832b05a`; testy uruchomiono z tego eksportu w `/tmp/p3-independent-review/candidate`, z tym samym wskazanym Pythonem 3.12.11, `PYTHONDONTWRITEBYTECODE=1` i `pytest -p no:cacheprovider`. Wynik autora został więc sprawdzony przez ponowne wykonanie, nie tylko odczyt logu. Dwa własne negatywne przypadki nie należą do tych 800 i pozostają odrębnie jawne.

## Ocena przekazania i granice wniosków

Odzyskałem cel, regułę, wariant, dozwolony zakres, źródła kryteriów, granice dowodów i następny krok z plików. Czytałem również implementację magazynu/archiwum, procedurę i skrypty kontrolne, testy P3, conftest, manifest i wyniki; nie polegałem wyłącznie na samoopisie wykonawcy. Nie potrzeba nowej merytorycznej wskazówki root, żeby przejąć korektę lub zaplanować P4.

Koszt nawigacji nadal istnieje: długi rejestr zawiera kolejne historyczne punkty wznowienia, a nadrzędny dokument ma historyczne statusy w nagłówku. Jawne pierwszeństwo aktualnego rejestru wystarcza do rozstrzygnięcia, ale nie dowodzi wygody dla U. Nie czytałem historycznych makiet w całości, ponieważ P3 nie zmienia UI; rzeczywiste kliknięcia nie są odbiorem estetyki. Nie mierzyłem aktywnego czasu U, nie porównuję produktywności zespołu, nie przyznaję N1–N3/E3 ani odbioru całej próby.

Wynik jest ograniczony do wskazanych lokalnych fixture i współpracujących instancji, przy zatrzymanych innych zapisach podczas oceny. Raport nie wykrywa nieznanych zamiarów ani ID utraconych po zamknięciu UI, nie daje transakcji obu JSON, gwarancji zasilania/sieciowego FS ani ochrony przed B0/ręcznym edytorem ignorującym procedurę. P4 musi ponownie zbadać zgodność po usunięciu elementów przejściowych.
