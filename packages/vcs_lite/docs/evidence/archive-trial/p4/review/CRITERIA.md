# Niezależne kryteria przeglądu P4 — przed projektem kontraktu

R: p4_reviewer, 2026-10-29. Baza: trial-archive-p3 / 200e271. To wyrocznia przeglądu, nie projekt implementacji i nie odbiór U.

Źródła: produktowe PROMPT-STARTOWY, WSPOLPRACA, PROBA-ARCHIWIZACJI (wynik P3 i przekazanie P4); nadrzędne PROBA-ZMIANY-ARCHIWIZACJA §3–10, §13, §16–17 i WSPOLPRACA §8. Odczytano także bazowe core/settings.py i core/archive.py w celu rozpoznania wejść, bez wykonania testów i bez edycji produktu.

| ID R | Konieczny wynik P4 / wyrocznia |
|---|---|
| R4-01 | Jawnie wskazany zakres usuwania: przejściowa flaga/sterowanie i wykonywalna stara ścieżka zapominania znikają z bieżącego produktu. Odpowiedź kompatybilności starego wywołania nadal odmawia jednoznacznie i kieruje do archiwizacji. Zachowane historyczne źródła/dowody nie są aktywną implementacją. |
| R4-02 | Nowa konfiguracja ma odtwarzalną zwykłą ścieżkę startu i archive/restore po restarcie. Brak pliku, legacy oraz dane P3 mają jawne zasady wejścia; usunięcie/brak/fałsz starej flagi nie włącza zapominania. Błędne lub nieobsługiwane dane nie są cicho traktowane jako pusta konfiguracja. |
| R4-03 | Przejście z ukończonego P3 zachowuje aktywne i archiwalne tożsamości, brakujące repo, notatki, preferencje oraz receipts. Zdefiniowana reakcja na niedokończone P2/P3 i niekompletne katalogi; brak automatycznego zaliczenia stanu tylko dlatego, że kolejka jest pusta. |
| R4-04 | Zwykłe zapisy wszystkich preferencji i dodawanie wpisów nie naruszają katalogu/archiwum. Stare wejście modelu oraz magazynu, stare żądanie przyjęte przed granicą, błędne ustawienia i stary wspierany klient nie mogą skasować obserwowanego wpisu. Niedozwolone wersje są jawnie odłączone proceduralnie. |
| R4-05 | Zachowana semantyka archive(A), utrata ack/retry(A), restore(B), retry(A): brak ponownego skutku A i cofnięcia restore. Konflikt ID/treści odmówiony. CAS/lock, błąd publikacji oraz błędne metadane odmawiają bez częściowej zmiany JSON i pamięci modelu. |
| R4-06 | Rollback ustalony na nowo dla rzeczywiście zapisanych danych P4. Wskazany bezpieczny cel lub naprawa naprzód; rzeczywisty kod wskazanych historycznych wydań sprawdzony, niedozwolony B0 jawnie odrzucony. Brak utożsamienia backupu z bezstratnym rollbackiem i brak obietnicy ochrony przed ręcznie uruchomionym dowolnym B0. |
| R4-07 | Kontrakt/REQ/DES/AT przed kodem, istotny RED, adekwatna regresja, kontrola czułości oraz niezależne próby negatywne dotyczą tego samego zamkniętego materiału. Zastąpione testy dawnych reguł rozliczone jawnie; historyczne dowody nadal odtwarzalne na swoich wydaniach. |
| R4-08 | Końcowy punkt wznowienia podaje techniczny wynik całej próby, granice zgodności, ograniczenia i koszt bez domyślnego odbioru U. Minimalny zakres, bez nowej platformy i bez dodatkowego utrzymywanego rejestru statusów. |

Najważniejsze zagrożenia do prób własnych: domyślne retired=false w nowym pliku; ustawienia starego klienta po nowej migracji; zwykły save omijający archiwum; niekompletna migracja mylnie uznana za finalną; podwójne zastosowanie historycznego receipt; dane o niezgodnej tożsamości; usunięcie flagi przełamujące bezpieczny rollback; przypisanie starej regresji zmienionemu materiałowi.

Stan: kryteria przygotowane przed otrzymaniem projektu P4. Oczekiwanie na zamknięty projekt kontraktu od root; produkt bez zmian.
