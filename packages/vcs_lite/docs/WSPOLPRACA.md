# vcs-lite — konwencja współpracy użytkownika i agenta

Przyjęta 2026-10-22 (użytkownik: „D1: tak D2: do docs/WSPOPLRACA.md”). Wzór: doktryna „Completed Staff Work” (memorandum płk. Archera J. Lercha dla Provost Marshal General armii USA, „Army and Navy Journal”, 29 stycznia 1942), BLUF z pisarstwa wojskowego oraz zamiar dowódcy i CCIR (informacje krytyczne dla decyzji dowódcy). Cel: użytkownik nie jest przeładowany treścią, a nadal podejmuje wszystkie ważne decyzje.

Zastępuje regułę promptu startowego „najpierw wypisz pytania”: na starcie sesji agent podaje rozumienie zadania w BLUF i tylko pytania z listy CCIR, każde z rekomendacją.

Wspólny język rozmów, makiet i kodu: [SLOWNIK.md](SLOWNIK.md). Dla paneli używamy nazw i oznaczeń A–F zamiast „lewe/prawe okno”.

## Model procesu

Mapa procesu na jednej stronie (DEC-VCS-150): węzeł wskazuje plik, który go opisuje; szczegóły zostają w tych plikach. Linie przerywane to luki do zamknięcia w krokach F5.2, F5.3 i F4.4 [planu naprawczego](PLAN-NAPRAWCZY-2026-11.md#6-rejestr-postępu).

```mermaid
flowchart TB
    NEED["Potrzeba (NEED)<br/>SPEC.md"] -->|uzasadnia| PROD["Produkt vcs-lite<br/>src/vcs_lite"]
    REQ["Wymagania REQ / AT<br/>SPEC.md · ACCEPTANCE.feature"] -->|określają wynik| INC["Przyrost = commit<br/>etap · fala planu"]
    PROD -->|rozwijany przez| INC
    INC -->|realizowany przez| TASK["Zadanie<br/>Punkt wznowienia · rejestr postępu"]
    PROC["Proces<br/>WSPOLPRACA · PROMPT-STARTOWY"] -->|organizuje| TASK
    RULES["Reguły<br/>SLOWNIK · reguły śledzenia w SPEC · DES"] -->|określają sposób| TASK
    USER["Użytkownik<br/>zamiar · decyzje CCIR · próbka"] -->|wyznacza mandat| RUN["Sesja agenta głównego"]
    RUN -->|zleca w węższym mandacie| SUB["Wykonawca (subagent)<br/>plan §7"]
    TASK -->|wykonywane w| RUN
    SRC["Dane źródłowe<br/>zrzuty · UI-REFERENCE · cytaty"] -->|czytane przez| RUN
    SUB -->|zmienia| WP["Produkty pracy w git<br/>src · tests · docs"]
    RUN -->|zmienia| WP
    WP -->|przechodzą| GATE["Bramki<br/>kopia indeksu · przegląd pokrycia · check_verified"]
    GATE -->|pozostawiają| EV["Dowody<br/>testy · TRACE · raport · Verified"]
    EV -->|przypięte do wersji| WP
    EV -->|weryfikują| REQ
    RUN -->|zgłasza| REG["Rejestr<br/>Q-VCS · OBS · PW"]
    REG -->|sprawy CCIR| USER
    USER -->|decyduje z cytatem| DEC["Decyzja DEC<br/>SPEC.md"]
    RUN -->|decyzja agenta w mandacie| DES["Decyzja agenta<br/>DES"]
    DEC -->|zamyka| REG
    EV -->|podstawa| DEC
    RUN -->|raportuje| VIEW["Raport BLUF<br/>Punkt wznowienia"]
    VIEW -->|pokazuje| USER
    TAG["Kamień milowy · tag · wersja w aplikacji"] -.->|brak: F5.2, F4.4| INC
    RISK["Rejestr założeń i niezgodności"] -.->|częściowy: tabela Otwarte, F5.3| REG
    classDef luka stroke-dasharray:5 3,stroke-width:2px
    class TAG,RISK luka
```

## Zasady

1. **Zamiar użytkownika** to `SPEC.md`, `DESIGN.md`, `ui-reference/` i „Punkt wznowienia”. W ich granicach agent sam ustala szczegóły (nazwy, kształt testów, kolejność drobnych zmian) i zapisuje każdą taką decyzję w dokumentach jako „decyzja agenta”, żeby użytkownik mógł ją później podważyć.
2. **Do użytkownika trafia tylko lista CCIR:**
   - zmiana czegoś, co użytkownik już zaakceptował;
   - odstępstwo od wzorca wyglądu;
   - luka albo sprzeczność w specyfikacji;
   - działanie nieodwracalne albo na zewnątrz: push, prawdziwe repozytoria, instalacja w `.venv`, publikacja;
   - zmiana kolejności prac;
   - blokada, której agent nie umie obejść.
3. **Decyzja jako gotowe działanie do podpisu:** jedna rekomendacja, jedno zdanie „dlaczego”, jedno zdanie „co, jeśli nie”; alternatywy najwyżej wymienione. Odpowiedź w formie „D1: tak”. Najwyżej 3 decyzje w wiadomości; pozostałe czekają w rejestrze pytań w `SPEC.md`.
4. **Układ każdej wiadomości:**
   - BLUF: 1–3 zdania, co zrobione i czego agent potrzebuje;
   - **Do decyzji** (D1–D3);
   - **Czeka na Ciebie**: zrzuty, kroki ręczne;
   - **Informacyjnie**: kilka linii; szczegóły w dokumentach, w wiadomości tylko odnośnik.
5. **Otwarte:** tabela (kiedy, mówi punkt 6); każdy punkt ma właściciela (użytkownik / agent) i następny krok. Żaden temat nie zostaje bez opiekuna; temat odłożony trafia do „Punktu wznowienia” albo rejestru pytań.
6. **Jeden temat na wiadomość** (użytkownik 2026-10-22: „Jeden tamtat na raz bo sie gubie”). Wiadomość dotyczy jednej sprawy: jednej decyzji albo jednej czynności użytkownika. Pełna tabela „Otwarte” tylko na prośbę albo na końcu etapu; poza tym na końcu jedna linia „Dalej: …”. Pozostałe tematy czekają w „Punkcie wznowienia” w `SPEC.md`, więc żaden nie ginie.
7. **Test przed wysłaniem:** czy agent podpisałby proponowane działanie sam i postawił na nie swoją reputację? Szkic jest dozwolony, ale kompletny, a nie przerzucający pracę na użytkownika.

## Obowiązujące reguły wykonania

- Język polski.
- **Commit i push:** od 2026-10-26 obowiązuje polecenie użytkownika „rob commity po kazdym logicznym przyroscie”. Agent wykonuje commit po logicznym przyroście bez ponownego pytania. Push wykonuje użytkownik albo agent na wyraźne polecenie; zgoda na commit nie obejmuje pushowania. Ta reguła zastępuje dawną zasadę „commity i pushe robi użytkownik”.
- **Jedna sesja commituje (DEC-VCS-155):** w repozytorium byte-brewery commituje tylko jedna sesja naraz (reguła stała, DEC-VCS-156). Gdy użytkownik prowadzi kilka sesji, wskazuje tę, która commituje; pozostałe czytają, analizują i raportują, ale nie dodają plików do indeksu i nie commitują. Wolne numery ID ustala sesja commitująca na bieżącym HEAD.
- Dodawaj i commituj tylko jawnie wskazane ścieżki (`git add <ścieżki>`, `git commit -- <ścieżki>`), nigdy cały katalog. Zachowuj niezwiązane zmiany użytkownika w indeksie i kopii roboczej. Przed commitem sprawdź przygotowaną wersję: `git checkout-index --all --prefix=<katalog tymczasowy>/`, dobrane testy w tej kopii, [kontrola aktualności TRACE](#kontrola-aktualności-trace-na-kopii-indeksu) i pełny log wyniku. Dla samej dokumentacji wystarczy kontrola odnośników/treści i istniejące testy śledzenia, bez pełnej suity produktu.
- **Pokrycie przy zmianie `src/`, `tests/` lub `tools/`** (REQ-VCS-210, DEC-VCS-138, DEC-VCS-141, od 2026-11-12; `tools/` od DEC-VCS-156): pełną suitę na kopii indeksu uruchamia [przegląd pokrycia](#przegląd-pokrycia-na-kopii-indeksu) zamiast zwykłego pytest. Kod 3 blokuje commit; lukę rozstrzyga się w tym samym przyroście. Przyrost, który zmienia tylko dokumentację (`docs/`), nie wymaga przeglądu; zmiana samych testów wymaga, bo usunięty test może zostawić funkcję niewykonaną.
- Nowe wymagania: najpierw commit specyfikacji, potem kod z testami i wygenerowanym TRACE. Naprawa zachowania już wymaganego korzysta z istniejących ID.
- TDD, nazwy testów od ID, linia `Trace:` w modułach.
- **ID testu (DEC-VCS-144, DEC-VCS-151):** test nosi ID elementu (REQ, AT albo DES), który opisuje sprawdzane zachowanie tak, że z jego treści da się wyprowadzić oczekiwany wynik; nie ID „najbliższego” elementu ani ogólnego wzorca. Dotyczy zwłaszcza testu zamykającego lukę pokrycia. Gdy żaden element nie opisuje zachowania, test nie powstaje: sprawa trafia do użytkownika (CCIR) z propozycją zdania DES albo REQ, a test dopiero po decyzji. Test sprawdza skutek widoczny dla użytkownika albo wywołującego (np. kolor wiersza na Canvas), nie pole prywatne.
- Zrzuty robi użytkownik; agent uruchamia okno i porównuje zrzut ze wzorcem.

## Kontrola aktualności TRACE na kopii indeksu

Test `test_req_vcs_207_matrix_is_current` tylko porównuje `docs/TRACE.md` z macierzą wygenerowaną z bieżących źródeł i niczego nie zapisuje (REQ-VCS-207, DEC-VCS-145). Przy weryfikacji indeksu uruchom w katalogu `packages/vcs_lite` wyeksportowanej kopii, Pythonem z `.venv` repo głównego (`python` poniżej oznacza ten interpreter), z logiem poza kopią, i przeczytaj pełny log:

```bash
python -m pytest -p no:cacheprovider -q tests/test_traceability.py > <log poza kopią> 2>&1
```

Zaliczony test oznacza, że `TRACE.md` w indeksie jest aktualny. Brakujący albo nieaktualny plik oblewa test komunikatem `docs/TRACE.md: REQ-VCS-207: …` z poleceniem generatora. Wtedy nie commituj: w katalogu `packages/vcs_lite` kopii roboczej uruchom generator `python tools/write_trace.py` ([skrypt](../tools/write_trace.py); jedyne polecenie, które zapisuje `TRACE.md`; spoza katalogu z `--root <packages/vcs_lite>`), sprawdź różnicę, dodaj `docs/TRACE.md` do indeksu razem z plikami przyrostu, wyeksportuj **nową** kopię i powtórz kontrolę. Jeśli pytest zgłosił inne błędy, usuń ich przyczynę przed ponowną weryfikacją.

To kontrola wersji zapisanej i powiązań, nie dowód poprawności zachowania produktu. Dobierz osobno testy zmienionego zachowania. Nie trzeba powtarzać pełnej suity tylko z powodu aktualizacji TRACE.

## Przegląd pokrycia na kopii indeksu

Dla przyrostu, który zmienia `src/`, `tests/` lub `tools/` (REQ-VCS-210, DEC-VCS-138, DEC-VCS-141, DEC-VCS-156). Projekt: DES-VCS-086, DES-VCS-087, tabela [T-VCS-02](DESIGN.md#t-vcs-02--rozstrzygnięcie-funkcji-w-analizie-luk); pojęcia: [primer, rozdział 3](PRIMER-WERYFIKACJA.md#3-analiza-pokrycia-strukturalnego-structural-coverage-analysis).

1. Przed `git add` sprawdź, że indeks nie zawiera cudzych zmian (`git diff --cached --name-only` pusty); jeśli zawiera, zatrzymaj się i zapytaj użytkownika — skrót drzewa indeksu ma być drzewem commita (decyzja agenta 2026-11-12, DEC-VCS-142). Po dodaniu plików przyrostu w korzeniu repozytorium zapisz `TREE=$(git write-tree)` (nie zmienia indeksu ani gałęzi), potem `git checkout-index --all --prefix=<kopia>/` i uruchom skrypt **z tej samej kopii** (importuje jej `tests/verification`), Pythonem z `.venv` repo głównego, z katalogiem wyników poza kopią; katalog wyników ma nie istnieć albo być pusty (narzędzie nie odczyta wyników poprzedniego przebiegu i niczego nie usuwa):

   ```bash
   python <kopia>/packages/vcs_lite/tools/coverage_review.py --root <kopia>/packages/vcs_lite --out <katalog wyników> \
       --version "<commit bazowy + opis przyrostu>" --tree "$TREE" --repo <korzeń repozytorium>
   ```

   Skrypt: [tools/coverage_review.py](../tools/coverage_review.py). Wyniki: `pytest.log` (pełny log suity), `coverage-json.log`, `coverage.json`, `raport.md` (z drzewem indeksu, wersjami narzędzi i podsumowaniem pytest), `trailer.txt` (DES-VCS-088). Ten przebieg zastępuje zwykłą pełną suitę i zawiera test aktualności TRACE.
2. Przeczytaj `pytest.log` w całości i `raport.md`. Kod wyjścia:

   | Kod | Znaczenie | Działanie |
   |---|---|---|
   | 0 | suita zaliczona, brak blokad | można commitować |
   | 1 | suita niezaliczona | napraw przyczynę według `pytest.log`; luk nie rozstrzygano |
   | 2 | błędne wywołanie, np. `--out` wewnątrz kopii albo niepusty, `--tree` niebędący skrótem drzewa | popraw polecenie; dla niepustego `--out` wskaż nowy katalog |
   | 3 | suita zaliczona, są blokady | rozstrzygnij każdą pozycję niżej, dodaj zmiany do indeksu, wyeksportuj **nową** kopię i powtórz |
   | 5 | kopia niezgodna z indeksem: indeks zmienił się po `git write-tree` albo plik pakietu w kopii różni się od drzewa; suita nie wystartowała, `trailer.txt` nie powstał | sprawdź, kto zmienił indeks (DEC-VCS-155); zapisz drzewo i wyeksportuj **nową** kopię, powtórz z nowym `--out` |
   | 4 | awaria pomiaru: `coverage json` z kodem ≠ 0, bez `coverage.json` albo z plikiem nieczytelnym | nie commituj; usuń przyczynę według `raport.md` i `coverage-json.log`, powtórz z nowym `--out`; luk nie rozstrzygano |

3. Rozstrzygnięcie pozycji raportu:
   - **luka bez rozstrzygnięcia:** dopisz test (obsługę zdarzeń wywołuj wprost, system zastępuj atrapą) i sprawdź, że oblewa po zepsuciu funkcji; wpis ANALIZA tylko wtedy, gdy zachowanie wymaga prawdziwego systemu, z dowodem (krok MANUAL-UI, nazwany test, DES);
   - **kandydat na kod martwy:** usuń kod, a gdy to dostęp dynamiczny, dopisz test, który go wykonuje;
   - **błąd rejestru, wpis nieaktualny:** popraw albo usuń wiersz w [rejestrze](POKRYCIE.md);
   - brak w wymaganiach albo zmiana zaakceptowanego zachowania to sprawa do użytkownika (CCIR), nie wpis w rejestrze.
4. **Commit z dowodem (DEC-VCS-142):** linię z `trailer.txt` (`Verified: coverage_review=0 tests=<n> tree=<skrót>`) wpisz w ostatnim akapicie wiadomości commita, razem z `Co-Authored-By`, bez pustej linii między nimi — git czyta trailery tylko z ostatniego akapitu. Po commicie w korzeniu repozytorium uruchom `python packages/vcs_lite/tools/check_verified.py --range HEAD^..HEAD` ([skrypt](../tools/check_verified.py)); oczekiwany kod 0, czyli trailer z kodem 0 i drzewem równym drzewu commita. Commity samej dokumentacji nie mają trailera i są pomijane. Pierwszy commit z trailerem: `a4c7b17`; audyt całego okresu: `--range a4c7b17^..HEAD`.
5. W wiadomości do użytkownika podaj kod wyjścia, liczbę testów, blokady i ich rozstrzygnięcie. Raport kopiuj do `docs/experiments/` tylko przy zamknięciu etapu albo zmianie rejestru.

Pomiar obejmuje tylko proces pytest (DEC-VCS-140); pomiar pamięci i testy wydajności działają w osobnych procesach, więc instrumentacja ich nie zmienia.
