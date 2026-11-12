# Plan naprawczy po przeglądzie SCM i weryfikacji (Q-VCS-070)

Status: PROPOZYCJA 2026-11-12, z przyjętymi DEC-VCS-142 (przypięcie dowodów do wersji) i DEC-VCS-143 (narzędzie bez ścieżki „fail-open”). Źródło ustaleń: [przegląd kalibracji](PRZEGLAD-WERYFIKACJI-2026-11.md), PW-01 do PW-19. Prośba użytkownika: „Przemyśl kompleksowy plan naprawczy na bazie recenzji i dobierz odpowiednie techniki inżynierskie aby je skutecznie zaadresować. Rozpoznaj co wyznacza kontekst dla czego.”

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
    POL["Polityka: cele poziomu D/A<br/>i praktyki dodatkowe (PW-13)"] --> EV["Zestaw dowodów<br/>dla rodzaju zmiany"]
    FC["Narzędzie fail-closed<br/>(PW-02, PW-11)"] --> TRUST["Wynik, któremu<br/>można ufać"]
    GEN["Kontrola TRACE bez zapisu<br/>(PW-10)"] --> PROC["Prostsza procedura<br/>weryfikacji indeksu"]
    TRUST --> PIN["Przypięcie wyniku do wersji<br/>(PW-01)"]
    EV --> PIN
    PROC --> PIN
    PIN --> STAT["Ewidencja statusu (PW-08)"]
    PIN --> REG["Rejestr ANALIZA<br/>z datą i commitem (PW-09)"]
    PIN --> RUN["Wersja działającej<br/>aplikacji (PW-05)"]
    DEC["Zapis decyzji<br/>(PW-07, PW-19)"] --> RULE["Reguła: test od ID elementu,<br/>który opisuje zachowanie (PW-03)"]
    RULE --> MAT["Macierz: pokrycie bezpośrednie<br/>i pośrednie (PW-06)"]
    RULE --> SAMPLE["Próbka ludzka<br/>i mutanty mechaniczne (PW-04)"]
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

## 4. Kryteria zamknięcia

- Każde ustalenie PW-01 do PW-14 ma rozstrzygnięcie: przyrost z commitem, decyzja „nie” z powodem albo przeniesienie z właścicielem.
- Ostatni commit zmieniający `src/` lub `tests/` ma trailer `Verified`, a polecenie sprawdzające potwierdza zgodność skrótu drzewa.
- Ponowny przegląd tym samym recenzentem, na zakresie od tego planu, nie zgłasza antywzorców o wadze wysokiej.

## 5. Ryzyka planu

| Ryzyko | Ograniczenie |
|---|---|
| Plan sam staje się przerostem (PW-12) | fale 1–2 są obowiązkowe (DEC-VCS-142, DEC-VCS-143); fale 3–4 tylko po decyzjach; każdy krok ocenia się kryterium „czy wynik zmienia decyzję” |
| Trailer bez wymuszenia znów jest deklaracją | polecenie sprawdzające po fakcie; hook gita tylko na wyraźne polecenie (zmiana środowiska użytkownika) |
| Próbka ludzka obciąża użytkownika | 2–3 testy i 1 wpis na etap, przygotowane przez agenta do oceny „zgadza się / nie” |
