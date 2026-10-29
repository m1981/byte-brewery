# Niezależny przegląd kontraktu P1 — 2026-10-29

Recenzent: subagent p1_contract_review, odczyt przed implementacją. Zapis ustaleń i ich rozliczenia przez A; nie podpis U.

Werdykt R: kontrakt technicznie gotowy do TDD po jednej korekcie granicy B0.

1. Bloker: B0 musi być zakończony od pierwszego zapisu schematu 2, a nie dopiero od aktywacji. Poprawiono granicę ochrony i DES-VCS-082.
2. Doprecyzować wymagane pola, generation, normalizację i realną operację wyłączenia ekspozycji. Uzupełniono DES-VCS-081 i DES-VCS-082; P1-06 użyje disable_archive_exposure na fixture z enabled=true, nie będzie to deklaracja wykonania P2.
3. Niezmienność po awarii dotyczy czasu przed udanym os.replace. Doprecyzowano punkt zatwierdzenia i brak pozornej odmowy po nim.
4. Zamiast obietnicy wszystkich przeplotów: sterowane harmonogramy osobnych procesów, nieistniejący plik i ponowienie po świeżym odczycie, limit odmowy <1 s. Uzupełniono P1-04.
5. R wskazał także PageOpener.on_compared odświeżający po samej nazwie. Zostanie objęty testem tożsamości widoku wraz z _run.done.

Fixture schematu 2 nie dowodzi zgodności z nieistniejącym jeszcze P2. Warunki te zachowano w opisie wyniku. Na etapie implementacji potrzebny przegląd rzeczywistych zmian.
