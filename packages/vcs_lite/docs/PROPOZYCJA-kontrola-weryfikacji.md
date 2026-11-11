# Propozycja: stała kontrola śledzenia, dokumentów i pokrycia (Q-VCS-069)

Status: PRZYJĘTE 2026-11-11 („d1-d3 tak”, DEC-VCS-137–139); obowiązujący zapis: [SPEC](SPEC.md#kontrola-weryfikacji--przyjęte-2026-11-11). Wersja z 2026-11-11; po przyjęciu DEC-VCS-140 wyłączyła z zakresu pomiar procesów potomnych. Odpowiedź na prośbę użytkownika o D3 z przeglądu pokrycia: „d3 zaproponuj jak to zrobic kompleksowo following SRP, separation of concern i rekomendowanych praktyk iznynierskich”. Pojęcia i źródła: [PRIMER-WERYFIKACJA](PRIMER-WERYFIKACJA.md). Wyniki przeglądu, z którego wyrasta propozycja: DEC-VCS-135, DEC-VCS-136.

## Cel

Ustalenia, które przegląd 2026-11-11 znalazł ręcznie, mają się pojawiać automatycznie przy każdym przyroście: osierocone elementy, testy poza macierzą, dokumenty bez odsyłacza, kod nigdy niewykonany w testach i kod martwy. Bez progów procentowych: każda luka dostaje kategorię i rozstrzygnięcie (primer, rozdz. 3.2).

## Zakres

| W zakresie | Poza zakresem (osobne tematy) |
|---|---|
| Reguła: każdy test prowadzi do REQ | Testowanie mutacyjne: wymaga instalacji `mutmut` w `.venv` |
| Reguła: każdy test ma wyrocznię (asercję) | 13 nieużywanych tokenów `ui/theme.py`: decyzja o wzorcu wyglądu |
| Reguła: dokumenty osiągalne od PROMPT-STARTOWY, odsyłacze i kotwice poprawne | MC/DC i pokrycie przepływu danych: za drogie dla tej klasy narzędzia |
| Analiza pokrycia gałęzi z procesami potomnymi i rejestrem rozstrzygnięć | Pokrycie zmienionego kodu jako bramka (najpierw raport, rozdz. „Etapy”) |

## Podział odpowiedzialności

Cztery osobne zagadnienia, każde z jednym powodem do zmiany. Wspólne jest tylko wczytanie korpusu (dokumenty, testy, moduły), które każda reguła czyta, ale żadna nie zmienia.

| Zagadnienie | Moduł | Wejście → wyjście | Efekty uboczne | Szybkość |
|---|---|---|---|---|
| Wczytanie korpusu | `tests/verification/corpus.py` | pliki → `Corpus` (definicje, odwołania, scenariusze, testy z AST, moduły) | tylko odczyt | < 1 s |
| Śledzenie ID | `tests/verification/trace_rules.py` | `Corpus` → lista błędów (REQ-VCS-200–208) | brak | < 1 s |
| Macierz | `tests/verification/trace_matrix.py` | `Corpus`, ostrzeżenia → tekst `TRACE.md` | brak (zapis robi test) | < 1 s |
| Jakość testów | `tests/verification/oracle_rules.py` (nie `test_…`, żeby pytest nie zbierał go jako testów) | `Corpus` → testy bez wyroczni (REQ-VCS-211) | brak | < 1 s |
| Spójność dokumentów | `tests/verification/doc_links.py` | katalog `docs/`, punkt startowy, wyjątki → zepsute odsyłacze, zepsute kotwice, dokumenty osierocone (REQ-VCS-209) | tylko odczyt | < 1 s |
| Analiza luk pokrycia | `tests/verification/coverage_gaps.py` | wykonane linie, zakresy funkcji z AST, odwołania do nazw, rejestr → ustalenia (REQ-VCS-210) | brak; nie importuje `coverage` | < 1 s |
| Adapter danych pokrycia | `tests/verification/coverage_data.py` | plik `.coverage` → wykonane linie per plik | tylko odczyt | < 1 s |
| Przebieg z pomiarem | `tools/coverage_review.py` | uruchamia suitę pod `coverage`, łączy dane, woła analizę, zapisuje raport i log | proces potomny, pliki w katalogu wyjściowym | czas suity + narzut |
| Konfiguracja pomiaru | `[tool.coverage]` w `pyproject.toml` | `branch = true`, `patch = ["subprocess"]`, `parallel = true`, `source` | — | — |
| Rejestr rozstrzygnięć | `docs/POKRYCIE.md` | ręcznie prowadzona tabela | — | — |

Zasady podziału:

- **Logika bez wejścia/wyjścia.** Reguły i analiza to czyste funkcje na prostych danych, testowane na małych przykładach bez gita, Tk i `coverage`. Tak samo działa dziś `traceability.py` i warstwa `core/`.
- **Port i adapter.** Analiza nie zna formatu `.coverage`; zna tylko „plik → wykonane linie”. Adapter jest jedynym miejscem zależnym od `coverage`, więc zmiana narzędzia pomiaru nie dotyka reguł.
- **Efekty uboczne tylko na brzegu.** Uruchamianie suity, łączenie danych z procesów i zapis raportu robi wyłącznie `tools/coverage_review.py`.
- **Polityka w danych, nie w kodzie.** Wyjątki dokumentów i rozstrzygnięcia luk są w dokumentach z uzasadnieniem, nie w stałych w kodzie.
- **Testy reguł dwojakie**, jak dziś w `test_traceability.py`: reguła na prawdziwym repo (szybka) oraz zachowanie samej reguły na małych przykładach.

## Proponowane wymagania

| ID | Treść |
|---|---|
| REQ-VCS-208 | Każdy test prowadzi przez swoje ID do co najmniej jednego REQ (wprost, przez tag AT albo przez powiązanie DES/VER/T/S). Test na ID bez takiej drogi oblewa sprawdzenie. |
| REQ-VCS-209 | Każdy plik w `docs/` jest osiągalny odsyłaczami od `PROMPT-STARTOWY.md` albo ma wpis w liście wyjątków z powodem. Każdy odsyłacz względny wskazuje istniejący plik, a kotwica istniejący nagłówek. |
| REQ-VCS-210 | Każda funkcja w `src/vcs_lite/` nigdy niewykonana w pełnej suicie ma wpis w rejestrze `docs/POKRYCIE.md` z kategorią ANALIZA albo DEZAKTYWOWANY, uzasadnieniem i dowodem, albo zostaje usunięta lub przetestowana. Funkcja niewykonana i bez odwołań do nazwy jest zgłaszana jako kandydat na kod martwy. Częściowe luki w wykonanych funkcjach są raportowane bez progu. |
| REQ-VCS-211 | Każdy test ma wyrocznię: asercję, `pytest.raises` albo wywołanie funkcji pomocniczej z asercją. |

Odpowiadające im zapisy do dodania przy akceptacji: DES-VCS-081 (podział z tabeli wyżej), VER-VCS-026 (testy reguł na przykładach i na prawdziwym repo, przebieg z pomiarem na kopii indeksu).

## Rejestr rozstrzygnięć `docs/POKRYCIE.md`

Klucz to symbol (`moduł:Klasa.metoda`), nie numer linii, więc wpisy przeżywają przesunięcia kodu. W rejestrze stoją tylko kategorie trwałe:

| Kategoria (primer 3.2) | W rejestrze? | Rozstrzygnięcie |
|---|---|---|
| ANALIZA: brak testu automatycznego z uzasadnieniem (np. `tk_popup`, prawdziwy schowek, `ui/main.py` jako proces) | tak | odsyłacz do kroku MANUAL-UI, DES albo DEC |
| DEZAKTYWOWANY | tak | powód i warunek, w którym kod się wykona |
| BRAK TESTU | nie | dopisać test w tym samym przyroście |
| BRAK W WYMAGANIACH | nie | zmiana specyfikacji (CCIR) |
| MARTWY | nie | usunąć |

Wpis bez odpowiadającej mu luki (kod już pokryty albo usunięty) jest zgłaszany jako nieaktualny, więc rejestr nie puchnie.

## Kiedy co działa

| Kontrola | Kiedy | Skutek |
|---|---|---|
| REQ-VCS-200–209, REQ-VCS-211 | każdy przebieg pytest, w tym weryfikacja indeksu (także dla samej dokumentacji) | błąd blokuje commit |
| REQ-VCS-210 | przyrost zmieniający `src/`: pełna suita na kopii indeksu uruchamiana przez `tools/coverage_review.py` zamiast zwykłego pytest | nowa niezarejestrowana funkcja niewykonana blokuje commit; reszta raportu informacyjnie |
| Raport do `docs/experiments/` | zamknięcie etapu albo zmiana rejestru | dowód z wersją, zakresem i logiem |

Pełna suita i tak jest uruchamiana przy zmianach kodu, więc dodatkowy koszt to tylko narzut pomiaru; zmierzę go w etapie 5.

## Etapy, każdy z osobnym commitem

1. **Specyfikacja:** DEC z cytatem, REQ-VCS-208–211, DES-VCS-081, VER-VCS-026; przeniesienie Q-VCS-069 do rozstrzygniętych.
2. **Podział `tests/traceability.py`** na `corpus`, `trace_rules`, `trace_matrix` w `tests/verification/`, bez zmiany zachowania. Dowód: `TRACE.md` bajt w bajt taki sam przed i po.
3. **REQ-VCS-208 i REQ-VCS-211.** Dziś obie przechodzą (po DEC-VCS-136 zero testów poza macierzą, zero testów bez wyroczni), więc reguły tylko utrwalają stan. Test reguły najpierw oblewa na przykładzie.
4. **REQ-VCS-209** oraz uporządkowanie 6 osieroconych plików (makiety z 2026-10-22, P18 inline, `time-groups.html`) i odsyłacz do primera w PROMPT-STARTOWY.
5. **REQ-VCS-210:** konfiguracja pomiaru, adapter, analiza, narzędzie, rejestr z rozstrzygnięciem dzisiejszych około 25 niewykonanych funkcji; pomiar narzutu.
6. **WSPOLPRACA:** krok pomiaru pokrycia w weryfikacji indeksu dla zmian `src/`.

Później, po kilku przyrostach z raportem: decyzja, czy pokrycie zmienionego kodu ma stać się bramką, i czy spróbować testowania mutacyjnego na jednym module.

## Ryzyka

| Ryzyko | Ograniczenie |
|---|---|
| Fałszywe „martwe” przy dostępie dynamicznym (`f"lane_{i}"`, `getattr`, nazwy w poleceniach Tk) | kandydat, nie automatyczne usunięcie; rozstrzyga człowiek lub agent z wpisem |
| Pomiar procesów potomnych zostawia pliki danych | `parallel = true`, łączenie i sprzątanie w narzędziu; katalog wyjściowy poza repo |
| Narzut pomiaru wydłuża weryfikację | pomiar w etapie 5; pomiar pamięci (REQ-VCS-100) zawsze bez `coverage`, bo instrumentacja zmienia zużycie |
| Rejestr staje się wysypiskiem | tylko dwie kategorie trwałe, wpisy nieaktualne zgłaszane automatycznie |
| Reguła dokumentów blokuje szybkie notatki | lista wyjątków z powodem; nowy dokument wymaga jednego odsyłacza |
