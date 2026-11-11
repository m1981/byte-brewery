## P21 — notatnik repo

Zaakceptowany wzorzec: [P21](../ui-mockups/p21-notatki-repo.html), DEC-VCS-133. D pod B, C nad F, wspólny nagłówek Historii przez całą szerokość. Notatnik domyślnie widoczny dla każdego repo; granica przesuwana i panel zwijany. Kompaktowe kolorowe +/− w B, E i F. Nazwy obszarów: [słownik](../SLOWNIK.md).

## P20 — paski przewijania (zaakceptowane 2026-10-27)

Wiążąca [makieta P20](../ui-mockups/p20-paski-przewijania.html), DEC-VCS-130, REQ-VCS-045. Natywne ttk.Scrollbar ze stale zarezerwowanym miejscem i odstępem toru 6 px. Nagłówki górnych list 28 px, poza przewijaniem. Historia: wspólny obrys, ciągła linia pod nagłówkiem i pojedynczy podział kolumn. Wszystkie listy i długie teksty przewijają się niezależnie.

# vcs-lite — wzorzec wyglądu okna E-01 (wariant A)

Wzorzec wybrany przez użytkownika 2026-10-21 (DEC-VCS-045). Obowiązuje zamiast szkicu ASCII E-01 w SPEC.md. Źródła, w kolejności ważności:

1. [`E-01.html`](E-01.html): makieta, z której pochodzą wszystkie wartości poniżej (CSS w nagłówku pliku). [`E-01-stany.html`](E-01-stany.html): stany spoza makiety, zaakceptowane P2–P10 (DEC-VCS-049), źródło sekcji 8. [`E-01-lista.html`](E-01-lista.html): lista plików w stylu PyCharma (DEC-VCS-052–057), źródło sekcji 9; [`E-01-scalanie.html`](E-01-scalanie.html): merge w toku P11 (DEC-VCS-068, DEC-VCS-069); [`E-01-podpowiedzi.html`](E-01-podpowiedzi.html): podpowiedzi i długie ścieżki P12 (DEC-VCS-071); [`E-01-staged.html`](E-01-staged.html): pusta grupa STAGED P13 (DEC-VCS-076); [`E-01-widok.html`](E-01-widok.html): przełącznik „Widok” P14 (DEC-VCS-092); [`E-01-projekt.html`](E-01-projekt.html): drzewo PROJEKT (DEC-VCS-089); [`E-04-szukaj.html`](E-04-szukaj.html): okno „Szukaj w plikach”, układ A (DEC-VCS-097), źródło sekcji 10; [`E-05-diff.html`](E-05-diff.html): diff lewo–prawo w przeglądarce (DEC-VCS-107), źródło sekcji 11; [`E-03-md-diff.html`](E-03-md-diff.html): wyrenderowany diff Markdown, wariant A bez przekreśleń (DEC-VCS-078); [`E-03-podkreslenia.html`](E-03-podkreslenia.html): zmienione słowa podkreśleniem, wariant U2 (DEC-VCS-087; zastępuje tło słów z E-03); **zastępuje listę plików z [`E-01.html`](E-01.html) i kwadraty z P1**.
2. [`E-01.png`](E-01.png): zrzut makiety wykonany przez użytkownika (1135 × 712 px); pokazuje, jak wartości wyglądają razem.
3. Ten dokument: każda wartość wypisana jawnie, z odwzorowaniem w Tk 8.6 i listą przybliżeń.

Zasada: nic z makiety nie jest pomijane. Każde odstępstwo w implementacji ma wpis w sekcji „Przybliżenia w Tk” albo „Do ustalenia”. Jednostki: piksele CSS (1 px CSS = 1 punkt ekranu macOS, czyli tyle samo, co jednostka w Tk na macOS).

## 1. Kolory

### Tokeny

| Token | Wartość | Użycie |
|---|---|---|
| `bg` | `#ffffff` | tło okna, obszaru plików, przycisków drugiego planu, pola wiadomości |
| `chrome` | `#ececee` | pasek tytułu, pasek stanu |
| `sidebar` | `#f2f2f5` | tło paska bocznego repozytoriów |
| `line` | `#dedee3` | wszystkie linie podziału (1 px) |
| `ink` | `#1d1d1f` | tekst podstawowy |
| `dim` | `#6e6e73` | tekst drugoplanowy: gałąź w pasku bocznym, nagłówki sekcji, katalog pliku, podpowiedzi, przyczyna, pasek stanu |
| `accent` | `#0a66d8` | zaznaczone repo, przycisk główny |
| `accent-soft` | `#e3eefc` | zaznaczony wiersz pliku |
| `mod` | `#b4690e` | status M (zmieniony); kropka stanu „zmiany” |
| `add` | `#1f7a3a` | status A (dodany) |
| `del` | `#c2302a` | status D (usunięty) |
| `ren` | `#2a5fb0` | status R (przeniesiony) |
| `unv` | `#7a7a80` | status ? (poza kontrolą) |
| `conf` | `#c2302a` | konflikt: kropka stanu, tekst znacznika „konflikt” |

### Kolory pojedyncze

| Wartość | Gdzie |
|---|---|
| `#fafafb` | tło paska narzędzi i panelu commita |
| `#eef0f3` | tło chipa gałęzi |
| `#3a3a40` | tekst chipa gałęzi; tekst licznika w pasku bocznym |
| `#4a4a50` | tytuł okna |
| `#c9c9cf` | obramowanie przycisków i pola wiadomości |
| `#dfe1e6` | tło licznika zmian (niezaznaczone repo) |
| `#dbe8fb` | tekst gałęzi w zaznaczonym repo |
| `#9fd3ad` | kropka stanu „czyste” |
| `#c7c7cc` | kropka stanu „niedostępne” |
| `#8e8e93` | nazwa repo niedostępnego |
| `#fbe3e1` | tło znacznika „konflikt” |
| `#f5f7fb` | wiersz pliku pod kursorem |
| `#f0f0f3` / `#d5d5da` | tło / obramowanie klawisza (`kbd`) |
| `#ffffff` | tekst na `accent`, tekst w kwadratach statusu |
| `rgba(255,255,255,.25)` na `accent` = `#478ce2` | tło licznika w zaznaczonym repo (wyliczone) |
| `#ff5f57`, `#febc2e`, `#28c840` | przyciski okna macOS; rysuje je system, nie aplikacja |

### Stany nieaktywne (`opacity: .45`, wartości wyliczone na tle `#fafafb`)

| Element | Tło | Obramowanie | Tekst |
|---|---|---|---|
| przycisk główny | `#8eb7eb` | `#8eb7eb` | `#ffffff` |
| przycisk drugiego planu | `#ffffff` z przezroczystością → `#fcfcfc` | `#e4e4e7` | `#979798` |

## 2. Typografia

Rodzina: systemowa macOS (`-apple-system`, SF Pro Text). Monospace: `ui-monospace`, SF Mono, Menlo. Wysokość linii bazowa 1.4.

| Element | Rozmiar | Grubość | Kolor | Uwagi |
|---|---|---|---|---|
| tekst bazowy | 13 | 400 | `ink` | |
| tytuł okna | 13 | 600 | `#4a4a50` | „vcs-lite — <repo>” |
| nazwa repo w pasku narzędzi | 15 | 650 | `ink` | |
| chip gałęzi | 12 | 400 | `#3a3a40` | strzałka `→` w `dim` |
| przyciski | 13 | 400 | `ink` | przycisk główny 600, biały |
| nagłówek „REPOZYTORIA” | 11 | 600 | `dim` | wersaliki, odstęp liter 0.06 em |
| nazwa repo w pasku bocznym | 13 | 600 | `ink` | biała na zaznaczeniu |
| gałąź w pasku bocznym | 11.5 | 400 | `dim` | `#dbe8fb` na zaznaczeniu |
| licznik / znacznik | 11.5 | 600 | `#3a3a40` | cyfry tabelaryczne |
| nagłówek grupy („STAGED”) | 11 | 650 | `dim` | wersaliki, odstęp liter 0.06 em |
| liczba w nagłówku grupy | 11 | 500 | `dim` | bez odstępu liter |
| nazwa pliku | 13 | 400 | `file-mod` | kolor według statusu (§9); usunięty z przekreśleniem |
| folder za nazwą i „← stara” | 12 | 400 | `dim` | odstęp 8 od nazwy (§9) |
| nazwa folderu | 13 | 400 | `ink` | węzeł widoku folderów (§9) |
| liczba plików w folderze | 12 | 400 | `dim` | „1 plik”, „2 pliki”, „5 plików” |
| przycisk folderu („+”, „−”) | 16 | 400 | `ink` | |
| podpowiedź przy wierszu | 11.5 | 400 | `dim` | |
| klawisz (`kbd`) | 11 (mono) | 400 | `ink` | |
| pole wiadomości | 13 | 400 | `ink` | |
| przyczyna nieaktywności | 12 | 400 | `dim` | poprzedzona „ⓘ” |
| pasek stanu | 11.5 | 400 | `dim` | |

## 3. Wymiary i odstępy

| Element | Wartości |
|---|---|
| okno | narożniki 12 (systemowe); szerokość makiety min. 860 |
| pasek tytułu | wysokość 38; poziomo 14; linia dolna 1 `line`; kropki 12 × 12 co 8 (systemowe) |
| pasek narzędzi | padding 10 × 14; odstęp 10; linia dolna 1 `line` |
| chip gałęzi | padding 2 × 9; promień pełny (999); odstęp wewnętrzny 6 |
| przycisk | padding 4 × 12; promień 6; obramowanie 1 |
| obszar główny | kolumny: pasek boczny 230, pliki reszta; wysokość min. 470 |
| pasek boczny | padding 10 × 8; odstęp między repo 2; linia prawa 1 `line` |
| nagłówek „REPOZYTORIA” | padding 6 × 8 |
| element repo | siatka: kropka 10 / tekst / licznik; odstęp 8; padding 7 × 8; promień 7; nazwa i gałąź w dwóch liniach |
| kropka stanu | 9 × 9, okrąg |
| licznik | min. szerokość 22; padding 1 × 7; promień pełny |
| stopka paska bocznego | przyklejona do dołu; padding 8 |
| obszar plików | padding górny 6 |
| nagłówek grupy | zastąpione przez §9: wysokość 24 = 6 + 15 + 3; boki 16; odstęp do liczby 8 |
| wiersz pliku | zastąpione przez §9: wysokość 24, bez kwadratu |
| panel commita | padding 12 × 14; siatka: pole / przyciski; odstęp 8 (pion) × 12 (poziom); linia górna 1 `line` |
| pole wiadomości | wysokość 64; padding 8 × 10; promień 8; obramowanie 1 `#c9c9cf` |
| przyciski commita | kolumna, odstęp 6; równa szerokość |
| linia przyczyny | pod polem i przyciskami, na całą szerokość; odstęp 6 po „ⓘ” |
| pasek stanu | padding 6 × 14; odstęp między pozycjami 14; linia górna 1 `line` |
| klawisz (`kbd`) | padding 0 × 4; promień 4; obramowanie 1, dolne 2 |

## 4. Elementy i ich stany

### Pasek tytułu
Tytuł „vcs-lite — <wybrane repo>”, wyśrodkowany. Bez wybranego repo: „vcs-lite”.

### Pasek narzędzi
Od lewej: nazwa wybranego repo; chip „⎇ <gałąź> → <upstream>”, a bez upstreamu „→ brak upstreamu”. Z prawej: „⇣ Pull” i „⟳ Odśwież”. Pull nieaktywny, gdy nie ma upstreamu; podpowiedź po najechaniu: „Gałąź nie ma upstreamu”.

### Pasek boczny repozytoriów
Nagłówek „REPOZYTORIA”. Element repo: kropka stanu, nazwa (pogrubiona), druga linia z gałęzią, licznik zmian po prawej.

| Stan repo (S-VCS-01) | Kropka | Druga linia | Prawa strona |
|---|---|---|---|
| ZMIANY | `mod` | „main”; z upstreamem „main · ↑<ahead> ↓<behind>” | licznik na `#dfe1e6` |
| CZYSTE | `#9fd3ad` | jak wyżej | brak licznika (P6) |
| KONFLIKT | `conf` | w trakcie merge „main · merge”, przy innych konfliktach sama gałąź (DEC-VCS-069) | znacznik „konflikt”: tło `#fbe3e1`, tekst `conf` |
| SCALANIE | `mod` | „main · merge”; z upstreamem „main · ↑<ahead> ↓<behind> · merge” (P11) | licznik albo nic, gdy lista pusta |
| NIEDOSTĘPNE | `#c7c7cc` | „niedostępne” | brak; nazwa w `#8e8e93` |
| zaznaczone | — | tło `accent`, nazwa biała, gałąź `#dbe8fb` | licznik `#478ce2`, biały |

Stopka: przycisk „⚙ Repozytoria…” otwiera Settings (E-02).

### Lista plików
Zastąpione przez §9 (DEC-VCS-052–057). Kolejność grup: CONFLICTS (gdy są), STAGED, CHANGES, UNVERSIONED. Teksty podpowiedzi przy wierszu pliku: CONFLICTS „rozwiąż w edytorze · spacja oznacz jako rozwiązany” (P1); STAGED „spacja unstage · dwuklik porównaj” (DEC-VCS-051); CHANGES i UNVERSIONED „spacja stage · dwuklik porównaj” (P7); dla obrazków i PDF „dwuklik pokaż” zamiast „dwuklik porównaj” (DEC-VCS-100). Słowa „spacja” i „dwuklik” w stylu `kbd`. Tło wiersza: zwykły `bg`, pod kursorem `#f5f7fb`, zaznaczony `accent-soft`; podpowiedź widoczna tylko na wierszu pod kursorem, najwyżej jedna (P12, DEC-VCS-071).

### Panel commita
Pole wiadomości z tekstem zastępczym „Opis zmian…   ⌘↩ commit · ⌘⇧↩ commit i push”. Obok, w kolumnie: przycisk główny „Commit do <repo>” i pod nim „Commit & Push”. Pod spodem linia przyczyny „ⓘ <commit_disabled_reason>”; ukryta, gdy commit jest możliwy.

### Pasek stanu
„Odświeżono HH:MM” (czas ostatniego odświeżenia wybranego repo) · „Dwuklik: porównanie w przeglądarce” · „⌘1–⌘9 wybór repo” (klawisze w stylu `kbd`).

## 5. Odwzorowanie w Tk 8.6

| Element | Widżet | Jak |
|---|---|---|
| kolory i czcionki | `tkinter.font.Font`, słownik tokenów w jednym module | czcionka `TkDefaultFont` (systemowa SF) w rozmiarach z tabeli; monospace `Menlo` |
| pasek narzędzi, panel commita, pasek stanu | `tk.Frame` z `bg` z tokenów | ramki `tk`, nie `ttk`, żeby kolory tła były dokładne |
| chip gałęzi, licznik, znacznik „konflikt”, `kbd` | `tk.Canvas` | prostokąt z zaokrąglonymi rogami i tekst |
| pasek boczny | `tk.Canvas` | elementy repo rysowane w całości: zaokrąglone zaznaczenie, kropka, dwie linie tekstu, licznik |
| lista plików | `tk.Canvas` | wiersze rysowane według §3 i §4, z obsługą zaznaczenia, kursora, spacji, Enter i dwukliku (DEC-VCS-047) |
| kwadrat statusu | `PhotoImage` 18 × 18 | generowany raz na literę i kolor |
| przyciski | `ttk.Button` w motywie aqua | przycisk główny jako przycisk domyślny (`default="active"`); kolory i promienie systemowe, nie z §1 i §3 (DEC-VCS-047) |
| pole wiadomości | `tk.Text` | obramowanie przez otaczającą ramkę; tekst zastępczy przez `FocusIn`/`FocusOut` |
| podpowiedź Pull | mała ramka `tk.Toplevel` po najechaniu | |

## 6. Przybliżenia w Tk

| Wartość z makiety | Ograniczenie Tk | Przybliżenie |
|---|---|---|
| grubości 550, 600, 650 | Tk ma tylko `normal` i `bold` | 600 i 650 → `bold`; 550 → `bold` (do oceny na zrzucie) |
| rozmiary 11.5 | Tk przyjmuje całe punkty | 11.5 → 12 (do oceny na zrzucie) |
| odstęp liter 0.06 em | brak w Tk | pominięty; wersaliki zostają |
| `rgba` i `opacity` | brak przezroczystości widżetów | kolory wyliczone (sekcja 1) |
| cienie okna, narożniki 12 | rysuje system | bez zmian |
| kolory, promienie i padding przycisków | przyciski natywne aqua (DEC-VCS-047) | wygląd systemowy zamiast `#0a66d8` i promienia 6 |
| zaokrąglenie pola wiadomości (8) | `tk.Text` nie zaokrągla | prostokątne obramowanie 1 px `#c9c9cf` |

## 8. Stany spoza makiety E-01 (P1 DEC-VCS-050, P2–P10 DEC-VCS-049)

Źródło: [`E-01-stany.html`](E-01-stany.html). Nowe wartości: kropka „w toku”, pasek postępu, znak pustego stanu `#b9bac0`; reszta to tokeny z sekcji 1.

### P1 Pliki w konflikcie
Grupa CONFLICTS jako pierwsza na liście; nagłówek grupy w `conf` (reszta jak nagłówek grupy). Wiersz: nazwa pliku w kolorze `conf` (kwadrat „!” zastąpiony przez DEC-VCS-053), podpowiedź „rozwiąż w edytorze · spacja oznacz jako rozwiązany” („spacja” w stylu `kbd`). Spacja z plikiem zawierającym znaczniki: pasek błędu P3 z tytułem „Oznaczenie jako rozwiązany nie powiodło się” i treścią „<plik>: plik nadal zawiera znaczniki konfliktu (linia N).” (REQ-VCS-024).

### P2 Konflikt w pasku narzędzi
Chip „N plik(i/ów) w konflikcie”: tło `#fbe3e1`, tekst `conf`, grubość 600, wymiary jak chip gałęzi. Zaznaczone repo w konflikcie: kropka `conf` z białą obwódką 2, znacznik „konflikt” na białym tle z tekstem `conf`. Przycisk commita nieaktywny z przyczyną „Rozwiąż konflikty przed commitem.”.

### P3 Komunikat błędu
Pasek na górze listy plików: margines 8 (góra) × 12 (boki) × 4 (dół); promień 8; tło `#fbe3e1`; lewa krawędź 3 `conf`; padding 8 × 10 × 8 × 12; siatka: znak / treść / zamknięcie, odstęp 4 × 10.
- znak „⚠”: `conf`, pogrubiony;
- tytuł „<Operacja> nie powiodła się”: 13, 600, `conf` (np. „Commit nie powiódł się”);
- treść od gita: monospace 12, wysokość linii 1.45, `ink`, zawijana, najwyżej 4 linie (dłuższa przewijana w pasku);
- „×”: 15, `dim`; zamyka pasek. Pasek znika też po następnej udanej operacji.
- Folder repozytoriów nie istnieje (E-02): ten sam pasek z tekstem „Katalog z repozytoriami nie istnieje: <ścieżka>”.

### P4 Operacja w toku
- pasek postępu: wysokość 2 przy dolnej krawędzi paska narzędzi; odcinek 30% szerokości w `accent`, przesuwany od lewej do prawej w 1.2 s, tylko w trakcie operacji; przy ograniczeniu ruchu pełna szerokość, bez animacji;
- napis w pasku narzędzi po chipie: 12, `dim`, np. „Wypychanie do origin…”;
- druga linia repo w pasku bocznym „w toku…”; kropka na zaznaczonym repo biała z obwódką 2 w kolorze `#84b2eb` (biel 50% na `accent`, wyliczone);
- Commit, Commit & Push i Pull nieaktywne z przyczyną „Trwa operacja na tym repozytorium.”; lista plików pozostaje widoczna.

### P5 Puste stany
Wyśrodkowane w obszarze plików: padding 40 × 24; odstęp 6; znak 26 w `#b9bac0`; nagłówek 15, 600; opis `dim`, szerokość do 46 znaków; ścieżka monospace 12 `dim`; przycisk z marginesem górnym 6.

| Sytuacja | Znak | Nagłówek | Opis | Akcja |
|---|---|---|---|---|
| nic nie wybrano | ▣ | Wybierz repozytoria | vcs-lite pokazuje repozytoria z folderu `<rootdir>` | „⚙ Wybierz repozytoria…” (przycisk domyślny) |
| repo są, brak wyboru | ← | Wybierz repozytorium | Kliknij je po lewej albo naciśnij ⌘1. | — |
| brak zmian | ✓ w `add` | Brak zmian | Kopia robocza <repo> jest zgodna z ostatnim commitem. | — |
| repo niedostępne | ⊘ | Repozytorium niedostępne | `<ścieżka>`; Folder nie istnieje albo nie jest repozytorium gita. | „⟳ Sprawdź ponownie” |

Pasek boczny bez repozytoriów: pod nagłówkiem „Brak” w `dim`, padding 4 × 8.

### P6 Repo czyste
Zielona kropka `#9fd3ad`, bez licznika.

### P7 Podpowiedź UNVERSIONED
„spacja stage · dwuklik porównaj”, jak w CHANGES.

### P8 Okno „Repozytoria do obserwowania” (E-02)
Okno modalne nad oknem głównym (`tk.Toplevel`, `transient`, `grab_set`): szerokość 420; promień 12 (systemowy).
- nagłówek „Repozytoria do obserwowania”: 15, 650; padding 16 × 18 × 4;
- podtytuł „z folderu `<rootdir>`”: `dim`, padding 0 × 18 × 10; ścieżka jako chip monospace 12 na `#eef0f3`, promień 5, padding 1 × 6; nieedytowalna w v1;
- lista: linie 1 `line` u góry i u dołu; wysokość do 220 z przewijaniem; padding 4 × 0; wiersz: pole wyboru natywne / nazwa / miejsce na dodatek, odstęp 10, padding 6 × 18; kolejność alfabetyczna;
- repo wybrane wcześniej, a nieobecne na dysku: na końcu listy, zaznaczone, nazwa w `#8e8e93`, po prawej „niedostępne” (12, `dim`); odznaczenie usuwa je z listy. Zaakceptowane (DEC-VCS-058).
- notka „Pokazane są repozytoria z pierwszego poziomu folderu. Zwykłe i ukryte foldery są pominięte.”: 12, `dim`, padding 8 × 18;
- stopka: tło `#fafafb`, linia górna 1 `line`, padding 12 × 18, odstęp 8; po lewej „Zaznaczono N z M” (12, `dim`); po prawej „Anuluj” i „Zapisz” (przycisk domyślny).

### P9 Pytanie o upstream
Natywne `tkinter.messagebox.askyesno`. Tytuł: „Gałąź <gałąź> nie ma upstreamu”. Treść: „Commit został zapisany. Wypchnąć gałąź do origin i ustawić upstream?”. Przyciski systemowe Tak / Nie.

### P10 Odłączony HEAD
Chip „⎇ odłączony HEAD · <7 znaków commita>”. Pull nieaktywny, podpowiedź „Odłączony HEAD: brak gałęzi do pull”. Commit & Push nieaktywny, podpowiedź „Odłączony HEAD: brak gałęzi do wypchnięcia”. Commit aktywny.

### P11 Merge w toku (DEC-VCS-068, DEC-VCS-069)
Źródło: [`E-01-scalanie.html`](E-01-scalanie.html). Dotyczy repo, w którym istnieje `MERGE_HEAD` (REQ-VCS-027).
- chip „merge gotowy do commita” w pasku narzędzi, gdy merge trwa i nie ma konfliktów: tło `accent-soft`, tekst `accent`, grubość 600, wymiary jak chip gałęzi, w miejscu chipa P2; przy konfliktach zostaje chip P2;
- pasek boczny: stan SCALANIE z §4; druga linia z dopiskiem „· merge” przy każdym trwającym merge, także w stanie KONFLIKT;
- pusty stan, gdy lista plików jest pusta: znak „⑂” w `#b9bac0`, nagłówek „Merge gotowy do commita”, opis „Konflikty w <repo> są rozwiązane, a wynik jest taki sam jak ostatni commit. Wpisz wiadomość i zatwierdź, żeby zakończyć merge.”;
- Commit aktywny po wpisaniu wiadomości także przy pustym Staged; Commit & Push według zwykłych reguł upstreamu.

### Odwzorowanie w Tk
- pasek błędu i puste stany: `tk.Frame` i `tk.Label` z tokenami; treść błędu w `tk.Text` tylko do odczytu, wysokość 4 linie;
- pasek postępu: `tk.Canvas` wysokości 2 z prostokątem przesuwanym przez `after()` wyłącznie w trakcie operacji (REQ-VCS-101);
- podpowiedzi po najechaniu: mała `tk.Toplevel` bez ramki.

## 9. Lista plików w stylu PyCharma (DEC-VCS-052–057)

Źródło: [`E-01-lista.html`](E-01-lista.html). Zastępuje kwadraty statusu, wiersze 28 pt i ścieżkę „katalog/**nazwa**” z wcześniejszych sekcji.

### Kolory nazw plików

| Nazwa | Wartość | Status |
|---|---|---|
| `file-mod` | `#002daa` | zmieniony (M, T) |
| `file-ren` | `#002daa` | przeniesiony, skopiowany (R, C) |
| `file-add` | `#0c7216` | dodany (A) |
| `file-unv` | `#a92c3e` | poza kontrolą (?) |
| `file-del` | `#6e6e73` | usunięty (D), z przekreśleniem |
| `conf` | `#c2302a` | konflikt |
| `folder-icon` | `#9aa0ab` | ikona folderu |
| `folder-act-hover` | `#e6e8ee` | tło przycisku „+”/„−” na wierszu pod kursorem |

`file-mod`, `file-add` i `file-unv` odczytane ze zrzutów PyCharma użytkownika; `file-ren` i `file-del` dobrane przez agenta (DEC-VCS-052).

### Wymiary

| Element | Wartość |
|---|---|
| nagłówek grupy | wysokość 24 = 6 (góra) + 15 + 3 (dół); od lewej 16 |
| wiersz pliku i węzła folderu | wysokość 24; tekst wyśrodkowany w pionie |
| widok płaski | nazwa pliku od 28; za nią folder nadrzędny (12, `dim`) po odstępie 8 |
| pusta grupa STAGED (P13b) | gdy repo ma jakiekolwiek zmiany, nagłówek „STAGED 0” zostaje na swoim miejscu, a pod nim jeden wiersz 24 pt od 28: „pusto · spacja na pliku dodaje go do commita” (12, `dim`; „spacja” w stylu `kbd`); wiersza nie da się zaznaczyć ani najechać, strzałki i ⌘A go pomijają; repo bez zmian i merge bez plików bez zmian (P5, P11a) (DEC-VCS-076, [`E-01-staged.html`](E-01-staged.html)) |
| długi tekst (P12) | folder albo „← stara” skracane w środku („…”), żeby zostało 16 pt przed podpowiedzią, a bez niej przed prawą krawędzią wiersza (16 od prawej); nazwa pliku, która nie mieści się sama, dostaje „…” na końcu, a folder znika (DEC-VCS-071, [`E-01-podpowiedzi.html`](E-01-podpowiedzi.html)) |
| widok folderów | strzałka 28 (szerokość 12; „▾” rozwinięty, „▸” zwinięty, `dim`); ikona 46 (16 × 13, `folder-icon`); nazwa folderu 68; pliki w folderze od 68, pliki z katalogu głównego od 46; bez folderu za nazwą |
| zmiana nazwy | „nowa” w kolorze `file-ren`, za nią „← stara” (12, `dim`) po odstępie 8 |
| węzeł folderu | pełna ścieżka katalogu; liczba plików po odstępie 8; najpierw węzły alfabetycznie, potem pliki z katalogu głównego |
| przycisk folderu | „+” w CHANGES i UNVERSIONED, „−” w STAGED, brak w CONFLICTS; pole 20 × 20, promień 5, 16 od prawej; widoczny na węźle pod kursorem i zaznaczonym; tło `folder-act-hover` |
| przełącznik „Widok” | kapsułka Zmiany, Foldery, Projekt w pasku narzędzi, przed Pull (P14, [`E-01-widok.html`](E-01-widok.html), DEC-VCS-092); zastępuje pole „Pokaż foldery” |
| drzewo PROJEKT | w widoku Projekt pod grupami zmian: nagłówek „PROJEKT N plików”, zagnieżdżone foldery co 18 pt (strzałka, ikona, nazwa), domyślnie zwinięte; zwinięty folder ze zmianami: „N zmian” 12 pt w `mod`; pliki niezmienione w `ink`, zmienione w kolorach statusu; podpowiedź na niezmienionym: „dwuklik czytaj” (`.md`) albo „dwuklik otwórz” ([`E-01-projekt.html`](E-01-projekt.html), DEC-VCS-089) |

### Zachowanie

- Spacja na węźle folderu: jak przycisk („+” stage wszystkich plików folderu w grupie, „−” unstage); w CONFLICTS nic.
- Dwuklik na węźle albo kliknięcie strzałki: zwija i rozwija; klawisze ← i → na zaznaczonym węźle: zwija i rozwija.
- Węzły domyślnie rozwinięte; stan zwinięcia pamiętany do zamknięcia okna.
- Wybrany widok zapisany w ustawieniach, wspólny dla wszystkich repo (REQ-VCS-025, DEC-VCS-091).

## 10. Okno „Szukaj w plikach” E-04 (DEC-VCS-097)

Źródło: [`E-04-szukaj.html`](E-04-szukaj.html), układ A (P15a) i stany P15c. Układ B (P15b) odrzucony.

### Nowe kolory

| Nazwa | Wartość | Użycie |
|---|---|---|
| `hit` | `#fde68a` | tło trafienia w linii, także na zaznaczonym wierszu |
| `toggle_on` | `#dbe8fb` | tło włączonego przełącznika „Aa” albo „W” |
| `toggle_on_edge` | `#b9d2f5` | obrys włączonego przełącznika |
| `placeholder` | `#a0a0a6` | tekst zastępczy pola frazy i maski |

### Wymiary i teksty

| Element | Wartość |
|---|---|
| okno | `tk.Toplevel` modalne, 720 × 420, nad oknem głównym (30 pt od góry, na środku), można przesuwać i zmieniać rozmiar; tytuł „Szukaj w plikach — <repo>” |
| pasek frazy | tło `panel`, padding 14 × 10, odstęp 10, linia dolna 1 `line` |
| pole frazy | wysokość 28, obrys 1 `control_border`, w fokusie 2 `accent`; „⌕” w `dim`; tekst zastępczy „Szukaj w <repo>” |
| przełączniki | „Aa” (wielkość liter), „W” (całe słowo, mono); 24 × 20, promień 5, tekst 12 600 `chip_ink`; włączony: tło `toggle_on`, obrys `toggle_on_edge`, tekst `accent`; podpowiedzi „Wielkość liter (⌥⌘C)”, „Całe słowo (⌥⌘W)”; skróty ⌥⌘C i ⌥⌘W zamiast ⌥C i ⌥W z makiety, bo ⌥C wpisuje „ć” na polskiej klawiaturze (DEC-VCS-109) |
| maska | etykieta „Pliki” 12 `dim`, pole 24 pt, szerokość ok. 150; tekst zastępczy „wszystkie” |
| wiersz wyniku | 24 pt, od 16 pt; linia 13 `ink` (podczas szukania `dim`), trafienia na tle `hit`; „…” w `dim` na początku przyciętej linii; z prawej (16 pt od krawędzi): nazwa pliku 13 w kolorze statusu albo `ink`, po 8 pt folder 12 `dim` (skracany w środku), po 4 pt numer linii 12 `dim`; zaznaczony `accent_soft`, pod kursorem `row_hover` |
| linia stanu | tło `chrome`, padding 14 × 6, tekst 12 `dim`: „N trafień w M plikach”, „Szukam…”; ostrzeżenie „Pokazano pierwsze 500 trafień · zawęź frazę albo maskę plików” w `mod`; z prawej klawisze ↑ ↓ wybór, ↩ otwórz, esc zamknij (`kbd`) |
| puste pole | na środku listy, `dim`: „Wpisz frazę. Szukam w plikach śledzonych przez git, w ich obecnej postaci na dysku.” |
| brak trafień | jak P5: „⌕”, „Brak trafień”, opis „„<fraza>” w plikach *.md, *.py, z rozróżnianiem wielkości liter, całe słowo.” (części tylko dla użytych opcji; bez maski „we wszystkich plikach”) |
| błąd | pasek P3 nad listą: „Wyszukiwanie nie powiodło się” i komunikat gita |

## 11. Diff lewo–prawo w przeglądarce E-05 (DEC-VCS-107)

Źródło: [`E-05-diff.html`](E-05-diff.html) (P16a, P16b, P16c) z tabelą wartości. Strona dzieli z diffem Markdown pasek, kartę, paletę jasną i ciemną (DEC-VCS-082) i motyw z menu Widok → „Motyw stron w przeglądarce”. Nowe tokeny strony: `--gutter` dla numerów linii i `--filler` dla zakreskowanej drugiej strony; wartości w makiecie i w `core/pagekit.py` (to kolory strony w przeglądarce, nie okna Tk). Kod 13 pt o stałej szerokości, wysokość linii 1,55, numery 12 pt w kolumnie 52 pt; 3 linie kontekstu; długie linie zawijane (DEC-VCS-108).

## 12. Panel „Historia” E-06 (DEC-VCS-118, DEC-VCS-119)

Źródło: [`E-06-historia.html`](E-06-historia.html) (układ, okno z panelem, stany). Reguły zachowania: H-01–H-49 w `PROPOZYCJA-historia.md`.

### Nowe kolory

| Nazwa | Wartość | Użycie |
|---|---|---|
| `lane_0` | `#0a66d8` | pierwszy tor grafu (jak `accent`) |
| `lane_1` | `#1f9e5a` | drugi tor |
| `lane_2` | `#c56a12` | trzeci tor |
| `lane_3` | `#8a4fd3` | czwarty tor (decyzja agenta: makieta pokazuje trzy) |
| `lane_4` | `#0e8f99` | piąty tor (decyzja agenta) |
| `lane_5` | `#c23d7a` | szósty tor (decyzja agenta) |
| `lane_6` | `#6b7a1f` | siódmy tor (decyzja agenta) |
| `lane_7` | `#5a6270` | ósmy tor (decyzja agenta); potem kolory od początku |
| `ref_local_ink` | `#0a4fae` | etykieta gałęzi lokalnej (tło `accent_soft`, 600) |
| `ref_tag` | `#fff3d6` | tło etykiety tagu |
| `ref_tag_ink` | `#7a5300` | tekst etykiety tagu |

Etykieta gałęzi zdalnej: tło `chip_bg`, tekst `chip_ink`.

### Wymiary i teksty

| Element | Wartość |
|---|---|
| układ | `tk.PanedWindow` pionowy: góra (pasek boczny pełnej wysokości, prawa kolumna: lista plików nad panelem commita) i historia; granica 6 pt z uchwytem 36 × 3 w `seg_thumb_edge` (pod kursorem nad granicą albo nagłówkiem `accent`; uchwyt leży na górze panelu, bo Tk nie rysuje na granicy); cały nagłówek historii poza kontrolkami też przeciąga granicę, kursor ↕ (DEC-VCS-121); historia domyślnie 240 pt, najmniej 120, góra najmniej 220; okno 1100 × 820 |
| nagłówek | tło `panel`, padding 14 × 7, linia dolna 1 `line`; „Historia” 13 650; pole filtra 300 × 24, obrys 1 `control_border`, „⌕” i tekst zastępczy „Filtr: wiadomość, hash albo autor” w `placeholder`; etykieta „Gałęzie” 12 `dim` i przełącznik „Wszystkie / Bieżąca” jak „Widok”; z prawej „N commitów” 12 `dim`; w historii ścieżki za przełącznikiem znacznik „Plik: <ścieżka> ✕” albo „Folder: <ścieżka> ✕”: tło `accent_soft`, tekst 12 `ref_local_ink`, promień jak chip, kliknięcie przywraca całą historię (DEC-VCS-124) |
| podział | lista commitów 62 % szerokości, szczegóły 38 %, linia 1 `line` |
| wiersz commita | 24 pt; kolumna grafu 16 pt na tor (najwyżej 8), plus 20 pt; kolumny: tytuł (reszta), autor 120 pt, data 104 pt, 12 `dim`; zaznaczony `accent_soft`, pod kursorem `row_hover` |
| graf | linia 2 pt w kolorze toru; kropka 8 pt w kolorze toru; merge: kropka pusta w środku (tło `bg`, obrys 2 pt); zaznaczony commit: kropka 10 pt; krawędź od commita do rodzica w całości: zmiana kolumny jako krzywa Béziera z pionowymi stycznymi na całą wysokość wiersza (24 pt), dalej prosta w kolumnie toru (DEC-VCS-123); przycięty tor: kropka pusta w środku w ósmej kolumnie |
| etykiety | przed tytułem, odstęp 6 pt; 11 pt, wysokość 16, padding 0 × 6, promień 4 |
| niewypchnięty | „↑” 12 700 `accent` przed etykietami, tytuł 650 |
| szczegóły | padding 10 × 14; tytuł 13,5 650; wiersz meta 12 `dim`: hash 12 mono `ink`, autor z e-mailem, data, „rodzic”/„rodzice” z hashami w `accent`; treść 12,5 `chip_ink`; nagłówek „PLIKI N” jak nagłówek grupy; pliki jak w liście plików (§9), podpowiedź „dwuklik porównaj” |
| stany | na środku listy, 12,5 `dim`: „Brak commitów pasujących do „<tekst>”.” z odnośnikiem „Wyczyść filtr” w `accent`; „Repo nie ma jeszcze commitów.”; „Repo niedostępne.”; błąd: „Nie udało się wczytać historii” i komunikat gita |

## 7. Do ustalenia (rejestr w SPEC.md)

- Q-VCS-030 i Q-VCS-031 rozstrzygnięte: DEC-VCS-047, DEC-VCS-048.
- Q-VCS-032 rozstrzygnięte dla P2–P10 (DEC-VCS-049, sekcja 8).
- Q-VCS-033 rozstrzygnięte: DEC-VCS-050 (P1).
# P17 / P19 — lista zmian według ostatniego zapisu

Przyjęte: DEC-VCS-125, DEC-VCS-126, DEC-VCS-127. Wzorzec kolumny +/−: [P17](../ui-mockups/P17-ostatnio-zmienione.html). Wzorzec separatorów: wyłącznie wariant **Czas względny** w [P19](../ui-mockups/p19-etykiety-czasu.html). Pozostałe warianty nie wchodzą do aplikacji. Szczegóły R-01–R-13 w [propozycji grup czasowych](../PROPOZYCJA-grupy-czasowe.md); REQ-VCS-042, REQ-VCS-043, DES-VCS-074. Sekcje Git pozostają, etykiety czasu bez liczników, pełne dane w dymku.

