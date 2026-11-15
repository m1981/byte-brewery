# Plan naprawczy po przeglądzie SCM i weryfikacji (Q-VCS-070)

Status: PRZYJĘTY 2026-11-12: DEC-VCS-142 (przypięcie dowodów do wersji), DEC-VCS-143 (narzędzie bez ścieżki „fail-open”), DEC-VCS-144–146 (fala 0). Postęp: [rejestr](#6-rejestr-postępu). Źródło ustaleń: [przegląd kalibracji](PRZEGLAD-WERYFIKACJI-2026-11.md), PW-01 do PW-19. Prośba użytkownika: „Przemyśl kompleksowy plan naprawczy na bazie recenzji i dobierz odpowiednie techniki inżynierskie aby je skutecznie zaadresować. Rozpoznaj co wyznacza kontekst dla czego.”

## 1. Przyczyny źródłowe

Technika: analiza przyczyn źródłowych (grupowanie objawów według mechanizmu, który je wytwarza). Naprawiamy mechanizm, nie pojedyncze objawy; inaczej objawy wracają przy następnym przyroście.

| Przyczyna źródłowa | Objawy (ustalenia) | Mechanizm |
|---|---|---|
| P1. Wynik weryfikacji nie jest elementem konfiguracji | PW-01, PW-08, PW-09, PW-11, PW-05 | Dowód powstaje w katalogu tymczasowym i w opisie; nic nie wiąże go z zawartością commita ani z wersją narzędzi i uruchomionej aplikacji. |
| P2. Narzędzia kontrolne bez wymagań na odporność | PW-02, PW-10, słabość w PW-17 | Kontrole przetestowano na ścieżkach poprawnych; brak przypadków negatywnych (awaria kroku, stare dane), a jeden test zmienia element, który sprawdza. |
| P3. Jedno źródło intencji (błąd wspólnego trybu) | PW-03, PW-04, PW-06, PW-07, PW-19 | Ten sam agent wybiera wymaganie dla testu, pisze test, wybiera mutanty i zapisuje decyzję; reguły śledzenia akceptują drogę pośrednią jako pokrycie. |
| P4. Dokumenty procesu jako zobowiązania i duplikaty | PW-12, PW-13, PW-14 | Praktyki dodatkowe opisane jak cele; lista testów w DESIGN powiela testy; nieścisłości w materiale wejściowym agenta. |

## 2. Co wyznacza kontekst dla czego

Kolejność wynika z zależności: element po lewej ustala warunki, w których element po prawej ma sens. Naprawa w odwrotnej kolejności daje pracę do powtórzenia.

```mermaid
flowchart LR
    POL["Polityka: cele poziomu D/A<br/>i praktyki dodatkowe (PW-13)"] -->|"określa"| EV["Zestaw dowodów<br/>dla rodzaju zmiany"]
    FC["Narzędzie fail-closed<br/>(PW-02, PW-11)"] -->|"daje"| TRUST["Wynik, któremu<br/>można ufać"]
    GEN["Kontrola TRACE bez zapisu<br/>(PW-10)"] -->|"upraszcza"| PROC["Prostsza procedura<br/>weryfikacji indeksu"]
    TRUST -->|"uzasadnia"| PIN["Przypięcie wyniku do wersji<br/>(PW-01)"]
    EV -->|"wyznacza zakres"| PIN
    PROC -->|"wyznacza kształt"| PIN
    PIN -->|"zasila"| STAT["Ewidencja statusu (PW-08)"]
    PIN -->|"datuje"| REG["Rejestr ANALIZA<br/>z datą i commitem (PW-09)"]
    PIN -->|"identyfikuje"| RUN["Wersja działającej<br/>aplikacji (PW-05)"]
    DEC["Zapis decyzji<br/>(PW-07, PW-19)"] -->|"umożliwia"| RULE["Reguła: test od ID elementu,<br/>który opisuje zachowanie (PW-03)"]
    RULE -->|"definiuje"| MAT["Macierz: pokrycie bezpośrednie<br/>i pośrednie (PW-06)"]
    RULE -->|"ukierunkowuje"| SAMPLE["Próbka ludzka<br/>i mutanty mechaniczne (PW-04)"]
```

| Element | Wyznacza kontekst dla | Dlaczego |
|---|---|---|
| Polityka celów (PW-13) | zestawu dowodów, dokumentów, PW-12 | Dopiero rozróżnienie „cel poziomu D/A” i „praktyka dodatkowa” mówi, który dowód jest obowiązkowy dla danej zmiany i co wolno uprościć bez długu audytowego. |
| Narzędzie fail-closed (DEC-VCS-143) | przypięcia wyniku (DEC-VCS-142) | Przypięcie do wersji fałszywego wyniku utrwala fałsz; najpierw wiarygodność instrumentu, potem jego zapis. |
| Kontrola TRACE bez zapisu (PW-10) | procedury w WSPOLPRACA, DEC-VCS-142 | Jeśli test przestanie zapisywać `TRACE.md`, znika 25-liniowa procedura „przed/po”; procedurę opisujemy raz, już w docelowym kształcie. |
| Schemat tożsamości wersji (DEC-VCS-142) | PW-08, PW-09, PW-05 | Ewidencja statusu, data sprawdzenia wpisu ANALIZA i wersja uruchomionej aplikacji używają tej samej tożsamości: skrót drzewa lub commit oraz znacznik „zmienione lokalnie”. |
| Zapis decyzji (PW-07, PW-19) | reguły śledzenia testów (PW-03) | Reguła „brak elementu opisującego zachowanie → decyzja użytkownika” działa tylko wtedy, gdy każda zmiana zaakceptowanego jest zapisana przy decyzji. |
| Reguła ID testu (PW-03) | macierzy (PW-06) i próbki (PW-04) | Rozdzielenie pokrycia bezpośredniego i pośredniego w TRACE wymaga ustalenia, co znaczy „test sprawdza wymaganie”; próbka ludzka ocenia właśnie to. |

## 3. Plan w falach

Każda fala to osobne przyrosty w zwykłym trybie: decyzja → REQ/DES → test, który oblewa z właściwego powodu → kod → weryfikacja kopii indeksu → commit.

### Fala 0 — decyzje wyznaczające kontekst (użytkownik)

| Sprawa | Ustalenie | Technika | Uwagi |
|---|---|---|---|
| Reguła ID testu i próbka ludzka | PW-03, PW-04 | testowanie oparte na wymaganiach; próbkowanie akceptacyjne | dawna D3 przeglądu, otwarta |
| Kontrola TRACE bez zapisu | PW-10 | rozdzielenie polecenia i zapytania (generator osobno, kontrola tylko porównuje) | zmienia REQ-VCS-207, więc decyzja |
| Zmiana dowodu DEC-VCS-139 | PW-07 | zapis zmiany kryterium akceptacji u decydenta | potwierdzenie wsteczne |
| Wersja w działającej aplikacji | PW-05 | identyfikacja ładowanej konfiguracji (load control) | zmiana produktu, osobna decyzja w fali 4 |

### Fala 1 — wiarygodność instrumentu (DEC-VCS-143)

| Krok | Ustalenia | Technika | Sprawdzenie |
|---|---|---|---|
| `coverage_review` „fail-closed”: pusty albo czyszczony katalog wyników, kod `coverage json` sprawdzany, osobny kod wyjścia dla awarii pomiaru | PW-02 | projektowanie bezpieczne przy awarii; wymagania operacyjne narzędzia z przypadkami negatywnymi (TOR w duchu DO-330 TQL-5) | testy z atrapą: awaria `coverage json` przy starym pliku, niepusty katalog, brak pliku JSON — każdy najpierw czerwony |
| `coverage` jako jawna zależność; test adaptera bez cichego pominięcia | PW-11, PW-02 | jawna identyfikacja środowiska (lista narzędzi) | `importorskip` zastąpiony zwykłym importem; test architektury bez zmian |
| Korpus z celowymi naruszeniami dla reguł śledzenia | PW-17 | test charakteryzujący z przypadkami błędnymi (seeded faults) | każda reguła 200–211 zgłasza swój zasiany błąd na jednym korpusie |

### Fala 2 — przypięcie dowodów do wersji (DEC-VCS-142)

| Krok | Ustalenia | Technika | Sprawdzenie |
|---|---|---|---|
| Skrót drzewa indeksu (`git write-tree`) liczony przed eksportem kopii i przekazywany do raportu; w raporcie wersje Pythona, pytest, coverage i podsumowanie pytest | PW-01, PW-11 | identyfikacja treścią (content-addressed): skrót drzewa indeksu jest identyczny ze skrótem drzewa commita, więc wiąże dowód z commitem bez zgadywania | test narzędzia: raport zawiera przekazany skrót i wersje; pierwszy przebieg na kopii |
| Trailer commita `Verified: coverage_review=<kod> tests=<n> tree=<skrót>`; polecenie sprawdzające, że `tree` z trailera równa się drzewu commita | PW-01 | zapis wyniku przy elemencie konfiguracji; audyt po fakcie jednym poleceniem | sprawdzenie na ostatnich commitach; procedura w WSPOLPRACA |
| Procedura w WSPOLPRACA w docelowym kształcie (po decyzji PW-10) | PW-01, PW-10 | jedno źródło procedury | REQ-VCS-209 (odsyłacze), wykonanie dosłowne |
| Nagłówek Punktu wznowienia wskazuje ostatni commit z trailerem zamiast ręcznej liczby | PW-08 | jedno źródło prawdy: stan wyprowadzany z dowodu, nie przepisywany | test dokumentów: nagłówek zawiera skrót istniejącego commita |

### Fala 3 — adekwatność śledzenia i niezależna intencja (po decyzji z fali 0)

| Krok | Ustalenia | Technika | Sprawdzenie |
|---|---|---|---|
| Reguła: test zamykający lukę ma ID elementu opisującego zachowanie; bez takiego — decyzja użytkownika. Poprawa testu `reduce_motion` (nowy DES po decyzji) i testów najechania (sprawdzają rysowanie, nie pole prywatne) | PW-03 | testy oparte na wymaganiach; asercje na efekcie obserwowalnym | mutant w rysowaniu najechania musi zostać zabity |
| TRACE rozdziela pokrycie bezpośrednie (`test_req_`, `test_at_`) od pośredniego (przez DES); REQ tylko z pośrednim oznaczone do przeglądu | PW-06 | śledzenie adekwatności, nie istnienia powiązania | test reguły na korpusie; lista REQ do przeglądu w TRACE |
| Mutanty generowane regułą (każda decyzja w zmienionej funkcji: odwrócenie warunku, zamiana porównania, usunięcie wywołania), nie wybierane przez autora testu | PW-04 | operatory mutacyjne stosowane systematycznie | ten sam skrypt na zmienionych funkcjach; raport z liczbą przeżytych |
| Próbka ludzka przy zamknięciu etapu: 2–3 testy względem REQ i 1 wpis rejestru, wynik jedną linią w SPEC | PW-04 | próbkowany przegląd niezależny | wpis z datą i uwagami; długi brak uwag to sygnał ostrzegawczy |

### Fala 4 — rejestr, dokumenty, produkt

| Krok | Ustalenia | Technika |
|---|---|---|
| Kolumna „Sprawdzone (data, commit)” i odcisk treści funkcji w `POKRYCIE.md`; zmiana odcisku daje „wpis podejrzany” | PW-09 | podejrzane powiązanie (suspect link) jak w narzędziach do wymagań |
| Plan testów w DESIGN zamrożony jako historyczny (zostają techniki i mapa przejść); bez dopisywania nazw testów | PW-12 | jedno źródło: listę testów daje generowany TRACE |
| Rozróżnienie „cel poziomu D/A” i „praktyka dodatkowa” w SPEC i WSPOLPRACA | PW-13 | jawna polityka celów (odpowiednik planu weryfikacji) |
| Poprawki dwóch zdań w primerze | PW-14 | errata materiału wejściowego |
| Dopisek do DEC-VCS-139 po decyzji z fali 0; dosłowne cytaty użytkownika zostają zasadą | PW-07, PW-19 | zapis zmiany przy decyzji |
| Wersja (commit i znacznik „zmienione lokalnie”) w tytule okna albo w logu przy starcie, po decyzji | PW-05 | identyfikacja ładowanej konfiguracji |

### Fala 5 — zlecenia, linia bazowa i jeden rejestr (DEC-VCS-152–154, zawężona przez DEC-VCS-156)

Stan po DEC-VCS-156: zlecenia w osobnych drzewach — „nie”; rejestr bez migracji; tag i analiza wpływu przy pierwszej funkcji. Bieżące brzmienie kroków: rejestr postępu §6. Tabela poniżej zachowuje pierwotny zamiar.

Zapożyczenia z procesu projektu mieszkanie (`~/PycharmProjects/mieszkanie/docs/PROCES.md` §3, §4, §8.4–8.5). Wzór służy tylko jako punkt wyjścia: reguły, które przyjmujemy, zapisujemy w dokumentach vcs-lite, żeby zmiana w innym repozytorium ich po cichu nie zmieniała.

| Krok | Ustalenia | Technika |
|---|---|---|
| Zlecenie wykonawcy jako niezmienny plik `docs/zlecenia/ZL-NNN.md`, wykonawca w osobnym drzewie git, narzędzie kontroli zakresu i testów zamrożonych na commicie; po wdrożeniu przestaje obowiązywać DEC-VCS-155 | PW-04 | kontrola konfiguracji zmiany (zakres i linia bazowa zlecenia) |
| Tag gita jako linia bazowa na końcu etapu; lista kontrolna analizy wpływu w WSPOLPRACA; razem z decyzją o F4.4 | PW-05 | linia bazowa konfiguracji; analiza wpływu zmiany |
| Jeden rejestr spraw i dziennik decyzji; migracja Q, OBS i PW. Przed migracją propozycja formatu ID i zmian reguł REQ-VCS-200–209 | PW-07, PW-19 | jeden rejestr z cyklem życia pozycji |

## 4. Kryteria zamknięcia

- Każde ustalenie PW-01 do PW-14 ma rozstrzygnięcie: przyrost z commitem, decyzja „nie” z powodem albo przeniesienie z właścicielem.
- Ostatni commit zmieniający `src/` lub `tests/` ma trailer `Verified`, a polecenie sprawdzające potwierdza zgodność skrótu drzewa.
- Kroki fali 5 zrobione albo przeniesione z właścicielem; reguły zleceń i rejestru opisane w dokumentach vcs-lite.
- Ponowny przegląd tym samym recenzentem, na zakresie od tego planu, nie zgłasza antywzorców o wadze wysokiej.

## 5. Ryzyka planu

| Ryzyko | Ograniczenie |
|---|---|
| Plan sam staje się przerostem (PW-12) | fale 1–2 są obowiązkowe (DEC-VCS-142, DEC-VCS-143); fale 3–4 tylko po decyzjach; każdy krok ocenia się kryterium „czy wynik zmienia decyzję” |
| Trailer bez wymuszenia znów jest deklaracją | polecenie sprawdzające po fakcie; hook gita tylko na wyraźne polecenie (zmiana środowiska użytkownika) |
| Próbka ludzka obciąża użytkownika | 2–3 testy i 1 wpis na etap, przygotowane przez agenta do oceny „zgadza się / nie” |

## 6. Rejestr postępu

Jedno źródło stanu planu. Aktualizuje agent główny po sprawdzeniu każdego kroku (§7); „zrobione” oznacza commit po weryfikacji kopii indeksu. TDD: „tak” — najpierw test oblewający z właściwego powodu; „charakteryzujący” — testy istniejącego zachowania, sprawdzane próbą mutacyjną; „nie” — tylko dokumenty albo konfiguracja, sprawdzane REQ-VCS-209, testem i wykonaniem opisu.

| Krok | Fala | Ustalenia | Co | Wykonawca | TDD | Status | Commit | Dowód |
|---|---|---|---|---|---|---|---|---|
| F0.1 | 0 | PW-03, PW-04, PW-07, PW-10 | Decyzje D1–D3; REQ-VCS-207 zmieniony przed kodem | użytkownik, agent główny | nie | zrobione | commit z tym rejestrem | DEC-VCS-144–146 |
| F1.1 | 1 | PW-02 | `coverage_review` fail-closed: pusty albo czyszczony `--out`, sprawdzany kod `coverage json`, osobny kod wyjścia dla awarii pomiaru | subagent | tak: testy negatywne z atrapą najpierw czerwone | zrobione 2026-11-12 | commit z tym wierszem | kod 4 „awaria pomiaru” (także nieczytelny raport), `--out` nowy albo pusty; czerwone: 5 + 5 asercji; mutanty 5/5 zabite; przegląd pokrycia na kopii indeksu: kod 0 |
| F1.2 | 1 | PW-11, PW-02 | `coverage` jako jawna zależność dev (bez instalacji: wersja 7.13.0 już jest w `.venv`), test adaptera bez `importorskip` | subagent (z F1.1) | nie: konfiguracja, sprawdzana testem | zrobione 2026-11-12 | commit z tym wierszem | `coverage>=7.13.0` w grupie dev, `uv lock --offline` bez instalacji; test adaptera bez `importorskip` |
| F1.3 | 1 | PW-17 | Korpus z zasianymi błędami: każda reguła REQ-VCS-200–211 zgłasza swój błąd | subagent | charakteryzujący: każdy przypadek sprawdzony wyłączeniem reguły | zrobione 2026-11-12 | commit z tym wierszem | `tests/test_seeded_faults.py`: 11 reguł zgłasza dokładnie swoje zasiane błędy, czysty korpus milczy; [mutanty 11/11](experiments/seeded-faults-20261112/mutanty.log) ([skrypt](experiments/seeded-faults-20261112/mutanty.py)) |
| F2.1 | 2 | PW-10 | Test TRACE tylko porównuje; osobne polecenie generatora (DEC-VCS-145) | subagent | tak: „nieaktualny TRACE oblewa” najpierw czerwony | zrobione 2026-11-12 | commit z tym wierszem | `test_req_vcs_207_matrix_is_current` tylko porównuje (plik nietknięty: bajty i mtime), `tools/write_trace.py` jedynym zapisem; wspólna `trace_file.expected_matrix`; czerwone: 5 asercji; mutanty 2/2; macierz identyczna z kodem z HEAD na tych samych źródłach; procedura „przed/po” usunięta z WSPOLPRACA |
| F2.2 | 2 | PW-01, PW-11 | Raport: skrót drzewa indeksu (argument), wersje Pythona, pytest i coverage, podsumowanie pytest | subagent | tak | zrobione 2026-11-12 | commit z tym wierszem (pierwszy z trailerem `Verified`) | DES-VCS-088; `--tree` wymagany, `raport.md` i `trailer.txt` dla kodów 0, 1, 3, 4; czerwone: 28 asercji; mutanty 8/8 |
| F2.3 | 2 | PW-01 | Trailer `Verified:` i polecenie sprawdzające zgodność skrótu drzewa z commitem | subagent | tak: na repo tymczasowym | zrobione 2026-11-12 | commit z tym wierszem | `tools/check_verified.py` (tylko odczyt gita); czerwone: 14 asercji; mutanty 7/7; na commitach sprzed trailerów — „brak trailera” jako stan wyjściowy |
| F2.4 | 2 | PW-01, PW-08 | WSPOLPRACA w docelowym kształcie; nagłówek Punktu wznowienia ze wskazaniem dowodu | agent główny | nie | zrobione 2026-11-12 | commit z tym wierszem | WSPOLPRACA: `git write-tree`, `--tree`, trailer w ostatnim akapicie, `check_verified` po commicie, indeks bez cudzych zmian; Punkt wznowienia: stan z trailera, wiersz skrócony do stanu i następnego kroku |
| F2.5 | 2 | PW-01 (krytyka 2026-11-15) | `coverage_review` sprawdza kopię względem indeksu przed suitą; `tools/` w zakresie bramki i `check_verified` (DEC-VCS-156) | agent główny | tak | zrobione 2026-11-15 | `a6f4df0` (specyfikacja), commit z tym wierszem | wymagany `--repo`, kod 5 bez trailera; czerwone: 7 testów na asercjach; mutanty 7/7; pierwszy przegląd z `--repo` na tym przyroście: wykrył `__pycache__` własnego importu (pominięte, test) oraz lukę `SearchDialog._focus_ring`, wykonywaną dotąd tylko przy prawdziwym fokusie okna (test wprost, zdanie w DES-VCS-057) |
| F3.1 | 3 | PW-03 | Reguła ID testu w WSPOLPRACA; testy najechania na skutek rysowania; `reduce_motion` — element opisujący albo decyzja użytkownika | agent główny + subagent | tak dla testów najechania (mutant w rysowaniu) i paska postępu | zrobione 2026-11-15 | `589c819`, `d2f7ec0`, commit z tym wierszem | stare testy przepuściły 9/10 mutantów rysowania, nowe zabiły 10/10; Q-VCS-071 rozstrzygnięte (DEC-VCS-151): reguła w WSPOLPRACA, DES-VCS-089 (ograniczenie ruchu), DES-VCS-090 (podpowiedź), zdania w DES-VCS-057/060/070, 7 testów przemianowanych; błąd paska postępu przy pierwszej operacji naprawiony (przerysowanie po nadaniu szerokości): test najpierw czerwony (1 px zamiast 972 px), mutant bez przerysowania zabity |
| F3.2 | 3 | PW-06 | TRACE: pokrycie bezpośrednie i pośrednie, REQ tylko z pośrednim do przeglądu (nowe REQ przed kodem) | agent główny (decyzja agenta 2026-11-15: zmiana na kilkadziesiąt linii, delegacja kosztowałaby więcej niż wykonanie) | tak | zrobione 2026-11-15 | `8386c0b` (REQ-VCS-212), commit z tym wierszem | kolumny „Testy bezpośrednie” i „Testy pośrednie”, sekcja „Do przeglądu”: REQ-VCS-008 i REQ-VCS-103 (61 z 63 obowiązujących REQ ma test bezpośredni) — do próbki F3.4; czerwone: 5 testów na asercjach; mutanty 3/3 |
| F3.3 | 3 | PW-04 | Mutanty generowane regułą dla zmienionych funkcji | — | — | nie (DEC-VCS-149) | — | ręczna próba mutacyjna przy testach istniejącego zachowania zostaje (§7) |
| F3.4 | 3 | PW-04 | Pierwsza próbka ludzka (2–3 testy, 1 wpis rejestru) | użytkownik | nie | czeka | — | — |
| F4.1 | 4 | PW-09 | `POKRYCIE.md`: kolumna „Sprawdzone (data, commit)” i odcisk treści funkcji; wpis podejrzany po zmianie | — | — | nie (DEC-VCS-149) | — | wpisy nieaktualne nadal zgłasza T-VCS-02 |
| F4.2 | 4 | PW-12, PW-13 | Plan testów w DESIGN zamrożony; rozróżnienie celów i praktyk dodatkowych | agent główny | nie | czeka | — | — |
| F4.3 | 4 | PW-14 | Errata primera | agent główny | nie | czeka | — | — |
| F4.4 | 4 | PW-05 | Wersja działającej aplikacji, razem z F5.2 | agent główny | tak | czeka: przy pierwszej funkcji (DEC-VCS-156) | — | — |
| F5.1 | 5 | PW-04 | Zlecenia `docs/zlecenia/ZL-NNN.md`, osobne drzewo git, narzędzie zakresu (DEC-VCS-152) | — | — | nie (DEC-VCS-156) | — | zamiast tego stała reguła jednej sesji commitującej (DEC-VCS-155); wracamy po incydencie |
| F5.2 | 5 | PW-05 | Tag linii bazowej na końcu etapu; lista kontrolna analizy wpływu w WSPOLPRACA (DEC-VCS-153); razem z F4.4 | agent główny | nie | czeka: przy pierwszej funkcji (DEC-VCS-156) | — | — |
| F5.3 | 5 | PW-07, PW-19 | Bez migracji (DEC-VCS-156): stare rejestry Q, OBS, PW zamrożone jako archiwum; jedna tabela „Otwarte” w Punkcie wznowienia; „Historia wznowień” i zamknięte Q do pliku archiwum | agent główny | nie | czeka: po zamknięciu planu | — | — |

## 7. Praca subagentów

Kroki oznaczone „subagent” wykonuje osobny agent z pełną instrukcją; agent główny nie oddaje weryfikacji — sprawdza wynik i robi commit. Kroki idą kolejno, bo commituje jedna sesja naraz (DEC-VCS-155).

**Instrukcja dla subagenta zawiera zawsze:**

1. Krok z rejestru, ustalenia PW, decyzje DEC i oczekiwany wynik; DES/REQ, które zmienia lub realizuje.
2. Lekturę obowiązkową: `docs/PROMPT-STARTOWY.md`, `docs/WSPOLPRACA.md` (reguły wykonania), ten plan (krok), właściwe DES/REQ, moduły i testy.
3. Zasady: TDD według kolumny TDD; najpierw szkielet zwracający pusty wynik, czerwony log z porażkami na asercjach; nazwy testów od ID; linia `Trace:` w modułach `src/`; pełne logi do wskazanych plików w scratchpadzie, bez ucinania; dokumenty po polsku.
4. Zakazy: bez `git add`, commitów i pusha; bez zmian poza zakresem kroku i bez dotykania nieśledzonych plików użytkownika; bez instalacji w `.venv`; bez uruchamiania okna i prawdziwej przeglądarki; przy sprawie z listy CCIR zatrzymać się i zgłosić.
5. Raport zwrotny: zmienione pliki, ścieżki logów czerwonego i zielonego przebiegu, decyzje agenta z uzasadnieniem, otwarte pytania, czego nie zrobiono.

**Agent główny po każdym kroku:**

1. Czyta całą różnicę (`git diff`) i porównuje zakres z krokiem.
2. Czyta czerwony log: każda porażka to asercja na treści, nie błąd importu.
3. Dodaje do indeksu wyłącznie pliki kroku, eksportuje kopię i uruchamia na niej przegląd pokrycia (zmiana `src/` lub `tests/`), kontrolę TRACE i kontrolę dokumentów; czyta pełne logi.
4. Przy testach istniejącego zachowania robi krótką próbę mutacyjną.
5. Aktualizuje rejestr postępu i robi commit; zgłasza użytkownikowi wynik i sprawy CCIR.

### 7.1 Koszt wykonawców (DEC-VCS-148)

**Gradacja modeli.**

| Klasa zadania | Przykłady | Model |
|---|---|---|
| projektowa: nowe REQ/DES, niejednoznaczność, przegląd, ocena ryzyka | F3.2 (nowa reguła macierzy), recenzja | Opus |
| implementacyjna z gotowym DES i listą testów | narzędzia, reguły, testy według planu | Sonnet |
| mechaniczna: zmiana nazw, errata, rejestr, uruchomienie skryptu | F4.3, poprawki odsyłaczy | Haiku albo agent główny bez wykonawcy |

Agent główny (weryfikacja, commit, decyzje) zostaje na modelu sesji. Dwie nieudane rundy kontroli w danej klasie podnoszą jej model o jeden poziom.

**Budżet wykonawcy.**

1. Instrukcja do 40 linii: krok, DEC/DES, pliki do zmiany, testy, zakazy; zasady ogólne przez odsyłacz do tego rozdziału, bez powtarzania.
2. Czytanie zawężone: `grep -n <ID>` i `sed -n <od>,<do>p`; zakaz czytania w całości `SPEC.md`, `DESIGN.md`, `TRACE.md`, `PRZEGLAD-*`, `docs/experiments/` i całych logów (z logu: linie `FAILED`/`E` i ostatnia linia).
3. Tylko testy dotknięte zmianą; pełną suitę uruchamia agent główny w przeglądzie pokrycia.
4. Raport do 15 linii: pliki, wynik czerwony/zielony (liczby), mutanty, decyzje, pytania.

**Weryfikacja skuteczności (po naprawach).** W rejestrze §6 każdy krok z wykonawcą dostaje w kolumnie „Dowód” model i liczbę tokenów z powiadomienia o zakończeniu.

| Miara | Punkt odniesienia (F1.1–F3.1, Opus) | Cel |
|---|---|---|
| Tokeny wykonawcy na krok | ok. 120–200 tys., średnio ok. 165 tys. | Sonnet ≤ 60 tys., Opus ≤ 100 tys. |
| Rundy poprawek po kontroli | 0–1 | bez wzrostu (≤ 1) |
| Bramki jakości | czerwony na asercjach, mutanty, przegląd pokrycia kod 0, `check_verified` kod 0 | bez zmian, wszystkie przy pierwszej kontroli lub po jednej poprawce |

Ocena po trzech krokach w nowym trybie: jeśli cele kosztu są spełnione, a bramki nie — wracamy do wyższego modelu dla tej klasy; jeśli spełnione oba — tryb zostaje.

