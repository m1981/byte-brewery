# Niezależny przegląd implementacji P2

R: p2_implementation_review, 2026-10-29. Odczyt źródeł, kontraktu P2 i powiązanych SPEC/DES; próby wyłącznie w katalogach tymczasowych. Nie zmieniono produktu, testów ani danych osobistych. Hashe sprawdzonej dostawy: review-hashes.json. Przegląd dotyczy drzewa roboczego po spec 14da4fb, nie samego commita specyfikacji.

## Ustalenia i rozliczenie

- R-P2-01, średnia ważność, zamknięte: adopcja settings przez reload/replay omijała odświeżenie istniejącego wybranego RepoView przy zmianie changes→project. Niezależna reprodukcja na rzeczywistym Git: alpha z commitowanym README.md; select/settle w changes; drugi zapis zmienia list_view na project; reload_archive_settings/settle dawało project_files()==[], zaś ręczne refresh pokazywało README.md. Przyczyna w _adopt_settings: odświeżane tylko nowe widoki, podczas gdy zwykły setter list_view odświeża wybrany widok. A dodał dwa zachowaniowe RED dla reload/replay. Po poprawce ponowiona niezależna reprodukcja daje README.md bez ręcznego refresh; oba testy przechodzą.
- R-P2-02, niska/średnia ważność, zamknięte: po reload nowego history_height model przyjmował wartość, ale panel zachowywał wcześniejszą wysokość. R wskazał statyczną lukę; A potwierdził zachowaniowym RED. Poprawka render synchronizuje paneconfigure tylko po zmianie wartości. Niezależnie uruchomiony test wysokości przechodzi wraz z testami istniejącego dialogu i błędów.

## Weryfikacja R

- 78 passed w 0,59 s: test_archive_commands.py, test_archive_compatibility.py, test_archive_model.py (core/app, bez Tk). Odczyt kodu potwierdza wspólny lock, CAS nowych poleceń, odczyt zgodnego receipt przed CAS, wspólny os.replace list/receipt i list/postępu. Testy są dodatkiem do analizy tych ścieżek, nie samodzielnym dowodem poprawności wszystkich harmonogramów.
- 22 passed w 2,94 s po poprawkach: tests/ui/test_archive_dialog.py, tests/ui/test_archive_errors.py, tests/ui/test_settings_dialog.py. Dostęp do sesji graficznej był autoryzowany przez eskalację; dane testowe tymczasowe. Zestaw zawiera 8 testów/parametryzacji nowego UI, w tym reload/replay projektu i wysokość.
- Niezależna reprodukcja R-P2-01 wykonana ponownie na poprawionym kodzie: PASS.
- Przeczytano check_b1.py/b1-actual-p2.json i mutants.json. Check B1 używa faktycznego modułu SettingsStore z zachowanego commita i danych zapisanych przez P2, w subprocess. Nie jest uruchomieniem całego GUI B1. Mutanty dotyczą konkretnie ponownego wykonania receipt i reaktywacji przez backfill; nie stanowią pełnego pokrycia mutacyjnego.

## Ocena i granice

Brak otwartych blokujących ustaleń implementacyjnych w sprawdzonym zakresie po poprawkach. Nie stwierdzono luki replay/CAS, tożsamości po przygotowaniu ani utraty stanu przez backfill w odczytanych ścieżkach i wykonanych próbach. Nie oznacza to formalnego dowodu wszystkich przeplotów, odporności na edytory ignorujące lock, utratę zasilania, zmianę symlinków dokładnie w trakcie transakcji ani zgodności B0.

Do zamknięcia technicznego P2 A musi jeszcze rozliczyć pełną regresję dokładnej dostawy, demo, zachowanie B1/P2 i dokumentację wpływu na cel główny. R nie zastępuje odbioru wyglądu/użyteczności przez U. Liczba testów, zielone wyniki, dwa wykryte mutanty ani próba odtworzenia kontekstu nie dowodzą oszczędności czasu U lub kosztu utrzymania procesu. P3/P4 oraz odbiór całej próby pozostają poza tym przeglądem.
