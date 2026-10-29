# Niezależny przegląd kontraktu P4

R: p4_reviewer, 2026-10-29. Podstawa: CRITERIA.md zapisane przed projektem; baza produktu trial-archive-p3 / 200e271. Przegląd 4 zmienionych dokumentów, bez zmian źródeł/testów i bez uruchamiania historycznej regresji. Nie jest to ocena implementacji ani odbiór U.

## Werdykt

Zakres i projekt rozwiązania są kompletne i proporcjonalne do końca próby. **Brak blokera projektu technicznego; przed uznaniem kontraktu za zamknięty potrzebne jedno krótkie doprecyzowanie proceduralne C1 poniżej.** Po tej korekcie można przejść do spec-commita i TDD. Nie wymaga ona nowego runtime, systemu wdrożeń ani dodatkowego testowego frameworka.

### C1 — granica twierdzenia o ukończonym P3 i warunek bezpiecznego startu

P4-02/REQ-057 mówią o przyjmowaniu wyłącznie ukończonego P3, a wymienione warunki odczytu dotyczą jedynie zawartości settings: flag, katalogu, pending i walidacji metadanych. Zewnętrzny dziennik zamiarów P3 oraz aktualność dowodu nie są częścią Settings. Należy jawnie rozdzielić:

- runtime sprawdza gotowość strukturalną pojedynczego pliku do importu;
- procedura wejścia do próby P4 wiąże importowane dane z ukończonym P3 oraz rozliczeniem jego znanych zamiarów;
- przed pierwszym zapisem P4 zatrzymuje się pozostałe zapisujące instancje; B0 pozostaje niedopuszczalne, bo jego odrzucenia formatu 3 nie zapewnia sama zmiana numeru schematu. Próba starego B1/P3 z wcześniejszą migawką jest kontrolowanym sprawdzeniem dodatkowego zabezpieczenia, nie zgodą na pozostawienie dowolnych starych procesów.

To doprecyzowanie prawdziwego zakresu dowodu i instrukcji, nie wymaganie by aplikacja znała zewnętrzny dziennik lub blokowała dowolne stare binarium. Root zwrócił uwagę na tę samą granicę w trakcie recenzji; uwzględniam interwencję jawnie.

## Pokrycie kryteriów

| Kryterium R | Ocena projektu |
|---|---|
| R4-01 | P4-03, ARC-DA14, DES-090 usuwają aktywne sterowanie/backfill/forget, zachowują jawny guard oraz możliwość dodawania wpisów. Historyczny kod ma pozostać historią. |
| R4-02 | P4-01/03 i DES-089 określają brak pliku, legacy, pierwszy zapis i restart; schema3 odrzuca pozostałe flagi. Wynik nie zależy od domyślnego retired=false. |
| R4-03 | P4-02 określa zachowanie katalogu, receipts, rozszerzeń i notatek oraz odmowę off/pending/braku katalogu. C1 precyzuje granicę proceduralnego ukończenia P3. |
| R4-04 | P4-03/05 obejmują model, save, stare wywołanie i stary odczyt przed migracją. C1 domyka operacyjne odłączenie niedozwolonych wersji. |
| R4-05 | P4-04 i mapa testów zachowują CAS/lock, awarie, pamięć modelu, receipts, ID/treść/tożsamości, callbacki i preferencje. |
| R4-06 | P4-05/REQ-059 jawnie kończą rollback B1/off: realna odmowa B1/P3 na nowych danych, B0 niedozwolone, reakcja naprzód zamiast obietnicy bezstratnego downgrade. Akceptowalne w zakresie §5 nadrzędnych założeń. |
| R4-07 | P4-06/DoD oraz mapa historycznych testów przewidują zachowaniowy RED, regresję, czułość i R; brak przenoszenia 807 testów na nowy materiał. |
| R4-08 | Zakres pozostaje końcem lokalnej próby; odbiór U i koszt oddzielone. Końcowy raport i aktualny punkt wznowienia pozostają wymaganiami dostawy, nie nowego dokumentu. |

## Uwagi nieblokujące i poza zakresem

- „Atomowy import” oznacza pojedynczy settings JSON; dwie kohorty nadal nie są jedną transakcją. W końcowym raporcie nie rozszerzać tego twierdzenia na oba pliki.
- Porównanie danych przed/po powinno rozróżniać zachowane dane użytkowe od zamierzonej zmiany schema_version, generation i usunięcia flag. Nie trzeba żądać identyczności całego JSON.
- Automatyczny downgrade, nowy bezpieczny rollback binarny, globalny nadzór instancji i wykrywanie nieznanych zamiarów pozostają poza zakresem. Brak tych funkcji nie jest blokerem.

## Materiał oceny

Diff czterech plików względem bazy 200e271: 78 dodanych linii; źródła/testy niezmienione. Hash projektu w chwili odczytu:

- `docs/PROBA-ARCHIWIZACJI.md`: `4255c9dc5ee8d95fd3e1faa6fc7aac68617a83d1dfe014dcea8c67baa97990b8`
- `docs/SPEC.md`: `e98ef63341bc1e37c6ad3ea4e0f922bea8dd50385faf43e4b456bc0979b1010e`
- `docs/DESIGN.md`: `b1a4fcdd234e5e3d4db4ecdf0f06acb5ee362aebb3542fec93f403b92484e2b4`
- `docs/ACCEPTANCE.feature`: `80c796aaa350f6f6d6aa9b98e2a984c1cc77c0d1f24406125a76dea59afd426b`

## Aneks — C1 zamknięte przed kodem

Wykonawca doprecyzował rejestr i REQ-057. Pierwsza wersja dopisku sprawdzała gate przed zatrzymaniem innych zapisów; R wskazał okno nieaktualności, wykonawca skorygował kolejność. Odczyt końcowy potwierdza: zatrzymanie pozostałych zapisujących instancji → końcowa kontrola historycznego gate/tożsamości wejścia → import przy nadal wstrzymanych zapisach. Runtime nadal waliduje tylko strukturę danych, a B0 jest jawnie wykluczone przed granicą.

**Ostateczny werdykt kontraktu: pozytywny, bez otwartych blokerów przed kodem.** Nie jest to wynik implementacji ani odbiór U.

Hashe końcowego kontraktu po C1:

- `docs/PROBA-ARCHIWIZACJI.md`: `79ec835fff8baa6687ff2355e45072308631dc99fc7456f81caad27d55d92ac7`
- `docs/SPEC.md`: `dd351bbcaab52d83e06e00b00748d218dd1a6e10048d11f1d8fa225730415c65`
- `docs/DESIGN.md`: `b1a4fcdd234e5e3d4db4ecdf0f06acb5ee362aebb3542fec93f403b92484e2b4`
- `docs/ACCEPTANCE.feature`: `80c796aaa350f6f6d6aa9b98e2a984c1cc77c0d1f24406125a76dea59afd426b`
