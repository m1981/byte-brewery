# Primer: śledzenie powiązań, pokrycie i testowanie mutacyjne

Wprowadzenie do metod, które odpowiadają na pytanie „skąd wiemy, że kod i testy są tym, czym mają być”. Powstało 2026-11-11 z rozmowy użytkownika z agentem po przeglądzie martwego kodu i martwych testów vcs-lite. To wiedza ogólna z pamięci agenta, nie norma projektu: obowiązujące reguły są w [WSPOLPRACA](WSPOLPRACA.md) i [SPEC](SPEC.md). Źródła na końcu nie zostały sprawdzone w sieci; poziom pewności jest podany przy każdym.

## 1. Trzy pytania, trzy rodzaje metod

| Pytanie | Rodzaj metody | Przykład w vcs-lite |
|---|---|---|
| Czy budujemy to, czego potrzeba? | walidacja: przegląd wymagań, makiety, akceptacja | DEC z cytatem użytkownika, makiety HTML, zrzuty |
| Czy każde wymaganie ma realizację i test, a każdy kod uzasadnienie? | śledzenie powiązań, pokrycie | [TRACE](TRACE.md), pomiar `coverage` |
| Czy testy naprawdę wykrywają błędy? | jakość testów: asercje, testowanie mutacyjne | test oblewa z właściwego powodu (TDD) |

Żadna metoda nie odpowiada na wszystkie trzy pytania. Każda ma ślepe plamki w innym miejscu, dlatego stosuje się je razem (rozdział 6).

## 2. Śledzenie powiązań w obie strony (bidirectional traceability)

- **W przód:** wymaganie → projekt → test → kod. Wykrywa wymagania bez projektu, bez testu albo bez realizacji.
- **Wstecz:** kod / test → wymaganie. Wykrywa elementy, których nikt nie zamówił: funkcje bez uzasadnienia i kod zbędny.

Wymagają go m.in. CMMI (praktyka REQM SP 1.4), Automotive SPICE (SWE.1–SWE.6), DO-178C (lotnictwo), ISO 26262 (motoryzacja), IEC 62304 (oprogramowanie medyczne).

**Ograniczenie:** śledzenie sprawdza, czy powiązanie *istnieje*, a nie czy jest *prawdziwe*. Moduł z poprawną linią `Trace:` przechodzi kontrolę, nawet jeśli połowa jego funkcji nie ma wywołań.

Typowe ustalenia:

| Ustalenie | Nazwa w praktyce | Co zrobić |
|---|---|---|
| Element bez powiązania z wymaganiem | osierocony element (*orphan*) | powiązać albo usunąć |
| Powiązanie, którego jeden koniec zmienił się po jego utworzeniu | podejrzane powiązanie (*suspect link*, termin z DOORS) | przejrzeć i potwierdzić albo poprawić |
| Dokument, do którego nic nie prowadzi | osierocony dokument (Sphinx: „document isn't included in any toctree”) | podlinkować albo zarchiwizować |

## 3. Analiza pokrycia strukturalnego (structural coverage analysis)

Pomiar, które części kodu wykonały się podczas testów, oraz **rozstrzygnięcie każdej luki**. Sama liczba procentowa jest tylko wejściem do analizy.

### 3.1 Kryteria, od najsłabszego

Przykład: `if a and b: zrób()`.

| Kryterium | Wymóg | Minimalny zestaw testów (a, b) |
|---|---|---|
| Instrukcje (*statement*) | każda linia wykonana | (T, T) |
| Gałęzie / decyzje (*branch / decision*) | każda decyzja raz prawdziwa i raz fałszywa | (T, T), (F, T) |
| MC/DC (*modified condition / decision coverage*) | każdy warunek osobno pokazuje wpływ na wynik decyzji | (T, T), (F, T), (T, F) |

MC/DC wymaga zwykle n + 1 testów dla n warunków i jest stosowane w oprogramowaniu krytycznym dla bezpieczeństwa (DO-178C poziom A, ISO 26262 ASIL D). Dla narzędzia takiego jak vcs-lite rozsądnym poziomem jest pokrycie gałęzi.

„Decyzja” to każde wyrażenie logiczne, nie tylko warunek `if` (FAA CAST-10). W Pythonie także `x = a and b`, `y if c else z` i warunki w wyrażeniach listowych; pomiar gałęzi w coverage.py nie rozróżnia warunków wewnątrz jednej linii.

### 3.2 Rozstrzyganie luk (DO-178C, punkt 6.4.4.3)

| Kategoria luki | Rozstrzygnięcie |
|---|---|
| Brak testu wynikającego z wymagań | dopisać test albo uzasadnić analizą |
| Braki w wymaganiach | poprawić wymaganie lub projekt, potem test |
| Kod zbędny, w tym martwy | usunąć |
| Kod dezaktywowany (celowo nieużywany w tej konfiguracji) | udokumentować i zapewnić, że się nie wykona |

Ważne założenie: pokrycie mierzy się **testami wynikającymi z wymagań**. Tylko wtedy luka coś znaczy. Test napisany po to, by trafić w linię, zaciera sygnał o brakującym wymaganiu.

### 3.3 Robić

1. Mierzyć testami z wymagań i każdą lukę przypisać do kategorii z 3.2.
2. Dobrać kryterium do ryzyka (3.1).
3. Znać ślepe plamki narzędzia: procesy potomne, wątki, kod uruchamiany tylko przez prawdziwe zdarzenia okna. Każde takie miejsce zmierzyć albo uzasadnić analizą.
4. Wykluczenia (`# pragma: no cover`) traktować jak decyzje, każde z powodem.
5. Podawać wynik z wersją, zakresem i logiem.
6. Sprawdzać połączenia między modułami, nie tylko moduły osobno (DO-178C: analiza sprzężenia danych i sterowania).
7. Patrzeć na pokrycie zmienionego kodu przy każdej zmianie (praktyka Google).

### 3.4 Nie robić

- Nie ustalać progu procentowego jako celu: liczba zaczyna sterować pisaniem testów (prawo Goodharta; główna teza Bryana Maricka).
- Nie utożsamiać „wykonane” ze „sprawdzone”: linia wykonana w teście bez asercji jest pokryta.
- Nie wykluczać hurtem całych warstw (np. „ui/ nie liczymy”) bez analizy każdego miejsca.
- Nie mierzyć jednorazowo: luki wracają przy zmianach.

## 4. Rodzina „pokryć” i ich wspólne ograniczenia

| Rodzaj pokrycia | Mierzy względem | Czego nie widzi |
|---|---|---|
| Strukturalne (instrukcje, gałęzie, MC/DC, ścieżki) | kodu, który istnieje | kodu, którego nie napisano |
| Wymagań (śledzenie powiązań) | zapisanej listy wymagań | wymagań, których nikt nie zapisał |
| Przepływu danych (ustawienie → użycie zmiennej) | przepływu wartości | jak strukturalne, ale wyłapuje więcej |
| Dziedziny wejść (klasy, granice, kombinacje par) | modelu wejść | wejść spoza modelu |
| Stanów i przejść | diagramu stanów (np. S-VCS-01) | stanów spoza diagramu |

Każde pokrycie mierzy, ile *modelu* przeszły testy. Wspólne ograniczenia całej rodziny:

- **Nie widzi braków** (*faults of omission*): czego nie ma w modelu, tego nie da się pokryć.
- **Nie mierzy jakości asercji** (problem wyroczni, *test oracle problem*): nie wie, czy test sprawdził wynik.

Rodzaje różnią się tym, co uznają za „wszystko”, więc się uzupełniają: pokrycie wymagań wykryje wymaganie bez realizacji, którego pokrycie kodu nie zobaczy, i odwrotnie.

## 5. Testowanie mutacyjne (mutation testing)

Narzędzie wprowadza do kodu małą zmianę (mutanta), uruchamia testy i sprawdza, czy któryś obleje. Mutant „zabity” oznacza, że testy wykrywają tę zmianę; mutant „przeżyły” to luka w testach.

```python
def is_large(n):          # mutant: n >= 3000
    return n > 3000

def test_large():
    assert is_large(5000)  # pokrycie 100%, a mutant przeżywa:
                           # brakuje testu granicy is_large(3000) is False
```

### 5.1 Co wykrywa, a pokrycie nie

- Kod wykonany, ale niesprawdzony: linia jest pokryta, a mutant przeżywa, bo żadna asercja nie patrzy na jej efekt.
- Słabe asercje: test sprawdza, że coś się pojawiło, ale nie co.
- Nieprzetestowane granice i warunki: w praktyce mocniej niż MC/DC, bo wymaga sprawdzenia wyniku, a nie samego wykonania.
- Kod zbędny: mutant bez wpływu na zachowanie bywa sygnałem, że kod niczego nie robi.

### 5.2 Czego nie wykrywa

1. **Braków.** Nie da się zmutować kodu, którego nie ma.
2. **Błędów w wymaganiach.** Jeśli kod i test zgodnie robią źle, mutant ginie, a wynik wygląda dobrze.
3. **Złożonych błędów.** Metoda zakłada, że programista robi małe pomyłki, a testy wykrywające proste błędy wykryją też złożone (DeMillo, Lipton, Sayward 1978). Badanie Just i in. (2014) potwierdza to w dużej mierze, ale nie zawsze.
4. **Wyglądu, użyteczności, wydajności, pamięci, współbieżności i zależności od czasu.**
5. **Rozróżnienia mutantów równoważnych.** Część przeżytych mutantów nie zmienia zachowania; rozstrzygnięcie wymaga ręcznej analizy i w ogólnym przypadku nie da się go zautomatyzować.
6. **Testów przespecyfikowanych.** Test sprawdzający przypadkowe szczegóły zabija mutanty równie dobrze jak test sensowny.
7. **Niczego poza kodem:** dokumentacji, ustawień, wartości wyglądu.

### 5.3 Koszt

Testy uruchamia się dla każdego mutanta. Narzędzia dla Pythona: `mutmut`, `cosmic-ray`. Przy suicie trwającej półtorej minuty pełny przebieg po całym kodzie trwa godzinami. Praktyka Google: mutanty tylko w zmienionym kodzie, pokazywane w przeglądzie zmiany (Petrović, Ivanković 2018).

## 6. Jak to się składa: model sera szwajcarskiego

Każda warstwa ma dziury, ale w innych miejscach.

| Luka | Co ją wykrywa | W vcs-lite |
|---|---|---|
| Brakujące wymaganie | przegląd wymagań, makiety, akceptacja | DEC z cytatem, makiety HTML |
| Wymaganie bez realizacji lub testu | śledzenie w przód | [TRACE](TRACE.md) |
| Kod bez uzasadnienia | śledzenie wstecz, pokrycie strukturalne | linia `Trace:`, pomiar `coverage` |
| Kod wykonany, ale niesprawdzony | testowanie mutacyjne | nie stosowane |
| Test przechodzący z niewłaściwego powodu | TDD: najpierw zobaczyć porażkę | reguła z [WSPOLPRACA](WSPOLPRACA.md) |
| Wygląd, pamięć, zdarzenia okna | zrzuty, próby ręczne, pomiary | [MANUAL-UI](MANUAL-UI.md), pomiar pamięci |

## 7. Studium przypadku: przegląd vcs-lite 2026-11-11

Wersja `d649ae4`, 708 testów przeszło pod pomiarem pokrycia instrukcji (bez gałęzi, bez procesów potomnych).

| Ustalenie | Kategoria | Rozstrzygnięcie |
|---|---|---|
| `draw_line_counts` w `ui/widgets.py` bez wywołań, zastąpiona przez `draw_compact_counts` | kod martwy | do decyzji: usunięcie |
| Obsługa okna niewykonywana w testach (podpowiedzi, `tk_popup`, schowek, `ui/main.py`) | brak testu; uzasadnienie analizą | atrapy w testach z założenia, odbiór w MANUAL-UI |
| DES-VCS-020, DES-VCS-022, DES-VCS-042 bez powiązania z REQ; 22 testy poza macierzą | braki w wymaganiach (osierocone elementy) | do decyzji: powiązać z REQ |
| DES-VCS-022 opisuje układ sprzed P21 | podejrzane powiązanie | do decyzji: przepisać |
| 13 tokenów `ui/theme.py` nieużywanych poza modułem | możliwy kod dezaktywowany | do rozstrzygnięcia osobno |
| 6 plików w `docs/` bez odsyłacza | osierocone dokumenty | do rozstrzygnięcia osobno |
| Testy bez asercji | — | brak; 10 testów sprawdza przez funkcje pomocnicze |

Ograniczenia tego przeglądu: tylko pokrycie instrukcji, bez procesów potomnych (`mdpage`, `textpage`, `main`) i bez testowania mutacyjnego. Testy `test_des_…` wynikają z projektu, nie z wymagań, więc według DO-178C ich pokrycie liczy się słabiej.

## 8. Słowniczek

| Polski | Angielski |
|---|---|
| śledzenie powiązań w obie strony | bidirectional traceability |
| analiza pokrycia strukturalnego | structural coverage analysis |
| pokrycie instrukcji / gałęzi | statement / branch coverage |
| kod martwy | dead code |
| kod dezaktywowany | deactivated code |
| kod zbędny | extraneous code |
| osierocony element | orphan |
| podejrzane powiązanie | suspect link |
| błąd zaniechania | fault of omission |
| problem wyroczni | test oracle problem |
| testowanie mutacyjne; mutant zabity / przeżyły | mutation testing; killed / surviving mutant |
| mutant równoważny | equivalent mutant |

## 9. Źródła

Bezpłatne:

| Źródło | Zawartość | Pewność agenta |
|---|---|---|
| NASA/TM-2001-210876, Hayhurst i in., „A Practical Tutorial on Modified Condition/Decision Coverage” (NASA NTRS) | kryteria pokrycia, prowadzenie analizy | wysoka |
| FAA CAST-10, „What is a ‘Decision’ in Application of MC/DC and Decision Coverage?” | definicja decyzji | wysoka |
| FAA CAST-17, „Structural Coverage of Object Code” | pomiar na kodzie źródłowym a wykonywanym | średnio-wysoka |
| DOT/FAA/AR-01/18, Chilenski, „An Investigation of Three Forms of the MC/DC Criterion” | odmiany MC/DC | średnio-wysoka |
| EASA CM-SWCEH-002, „Software Aspects of Certification” | pokrycie, kod martwy i dezaktywowany | wysoka co do istnienia, średnia co do zakresu |
| NASA NPR 7150.2 i podręcznik NASA-HDBK-2203 | wymagania NASA z praktycznymi wskazówkami | wysoka co do istnienia |
| Brian Marick, „How to Misuse Code Coverage” (1999) | czego pokrycie nie mówi | wysoka |
| Google Testing Blog, „Code Coverage Best Practices” (2020); „Code Coverage at Google” (ESEC/FSE 2019) | pokrycie zmienionego kodu | wysoka |
| Martin Fowler, „TestCoverage” (bliki) | pokrycie jako wskazówka, nie miara jakości | wysoka |
| Dokumentacja coverage.py | gałęzie, wykluczenia, procesy potomne | wysoka |
| Jia, Harman, „An Analysis and Survey of the Development of Mutation Testing” (IEEE TSE 2011) | przegląd testowania mutacyjnego | wysoka |
| DeMillo, Lipton, Sayward, „Hints on Test Data Selection” (IEEE Computer 1978) | założenia testowania mutacyjnego | wysoka |
| Just i in., „Are Mutants a Valid Substitute for Real Faults in Software Testing?” (FSE 2014) | mutanty a prawdziwe błędy | wysoka |
| Petrović, Ivanković, „State of Mutation Testing at Google” (ICSE SEIP 2018) | testowanie mutacyjne w dużej skali | wysoka |

Płatne: normy DO-178C i DO-248C (RTCA), ISO 26262, IEC 61508, IEC 62304; książka Leanna Rierson, „Developing Safety-Critical Software” (CRC Press).
