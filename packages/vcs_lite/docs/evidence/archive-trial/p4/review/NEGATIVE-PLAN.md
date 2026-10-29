# Plan własnych prób negatywnych R P4

Zapisany przed otrzymaniem implementacji; konkretne API zostanie dopasowane po zamkniętym kandydacie. Tylko nowe fixture /tmp, bez osobistych danych i bez modyfikacji produktu.

1. Z legacy i nowego settings: próba pominięcia nieobecnego repo zwykłym save/model.set_repos przed jawnym startem i po starcie. Wyrocznia: odmowa + identyczne bajty/pamięć; dodawanie nadal poprawne.
2. Import P3: flagi off/missing, pending niepuste, pusty pending z brakującą tożsamością, dodatkowy osierocony wpis, receipts z błędną akcją/generacją. Każdy odrzucony bez zapisu, w tym przez zwykłą zmianę preferencji.
3. Schemat 3: wstrzyknięte dawne flagi, brak archive_v1, brak entries/receipts, unknown version, catalog mismatch, zmieniony alias/root. Odczyt/zapis/komenda bez utraty danych i bez cichego downgrade.
4. archive(A), restore(B), restart, retry(A) ze starą migawką: zwrócony historyczny wynik A, bieżący wpis active, brak nowego zapisu. Ten sam ID z inną treścią odmówiony. Po dodaniu nowego wpisu katalog kompletny.
5. Awaria podczas importu i przy zwykłym dodatku/preferencji: JSON i pamięć pozostają poprzednie. Równoległe/zastane lock i stale odmawiają; ponowienie z nową migawką wykonalne.
6. Rzeczywiste SettingsStore B1/P3 na schemacie3: load oraz save z migawką sprzed importu odmawiają bez zmiany bajtów. Brak deklaracji bezpieczeństwa B0. Weryfikacja, że procedura wejścia wyklucza stare procesy przed finalnym gate/importem.
7. Manifest: zgodność zamkniętego commita z kodem/testami/config/dowodami i pełną regresją; wejście P3 z prawdziwym historycznym gate; brak przypisania nowego wyniku historycznemu materiałowi. R4-08 obejmuje też nadrzędne PROBA-ZMIANY-ARCHIWIZACJA §17 i aktualny punkt wznowienia.

To lista hipotez, nie obowiązek mnożenia automatów. Próby dobierane do rzeczywistego diff i dowodów kandydata; pełnej historycznej regresji nie uruchamiać ponownie bez przyczyny.
