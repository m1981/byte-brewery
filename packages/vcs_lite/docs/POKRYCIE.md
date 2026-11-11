# Rejestr rozstrzygnięć pokrycia (REQ-VCS-210)

Funkcje `src/vcs_lite/`, których pełna suita nie wykonuje, a które zostają w kodzie z uzasadnieniem. Rozstrzyganie według [T-VCS-02](DESIGN.md#t-vcs-02--rozstrzygnięcie-funkcji-w-analizie-luk); przebieg i raport: `tools/coverage_review.py` (DES-VCS-087). Pojęcia: [primer, rozdział 3.2](PRIMER-WERYFIKACJA.md#32-rozstrzyganie-luk-do-178c-punkt-6443).

- **Symbol:** ścieżka modułu względem `src/` i kwalifikowana nazwa, np. `vcs_lite/ui/main.py:main`.
- **Kategoria:** tylko trwałe — ANALIZA (brak testu automatycznego, zachowanie sprawdzone inaczej) albo DEZAKTYWOWANY (celowo nieużywane w tej konfiguracji). Brak testu, brak w wymaganiach i kod martwy rozstrzyga się w przyroście, nie tutaj.
- **Dowód:** krok [MANUAL-UI](MANUAL-UI.md), DES albo DEC, który pokazuje, jak zachowanie jest sprawdzane.
- Wpis dla funkcji wykonanej, abstrakcyjnej albo usuniętej jest zgłaszany jako nieaktualny; usuń go.

| Symbol | Kategoria | Uzasadnienie | Dowód |
|---|---|---|---|
