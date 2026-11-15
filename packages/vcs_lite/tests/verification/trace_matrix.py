"""The text of docs/TRACE.md (REQ-VCS-207): REQ -> design, scenarios, verification, direct and indirect tests (REQ-VCS-212),
modules, the REQs with indirect tests only, and the reverse lists.

Returns text only; trace_file adds the warnings and only tools/write_trace.py writes the file (DEC-VCS-145).
Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

from collections.abc import Iterable

from verification.corpus import Corpus, test_id
from verification.trace_graph import (indirect_only, links, module_ids, req_to, req_to_at, req_to_tests, rows,
                                      scenario_reqs, superseded, withdrawn)

SCENARIO_STATUSES = ("@proposal", "@decision_pending", "@dormant")


def _joined(ids: Iterable[str]) -> str:
    return ", ".join(sorted(ids)) or "—"


def render_matrix(c: Corpus, warnings: list[str]) -> str:
    at, ver, des = req_to_at(c), req_to(c, "VER"), req_to(c, "DES")
    tests, mods = req_to_tests(c), module_ids(c)
    out = ["# vcs-lite — macierz śledzenia powiązań", "",
           "Plik generowany przez `tools/write_trace.py` (REQ-VCS-207); `tests/test_traceability.py` sprawdza jego aktualność. "
           "Nie edytować ręcznie.", "",
           "## Wymaganie → projekt, scenariusze, weryfikacja, testy, kod", "",
           "| REQ | DES | AT | VER | Testy bezpośrednie | Testy pośrednie | Moduły |", "|---|---|---|---|---|---|---|"]
    for r, d in sorted(rows(c, "REQ").items()):
        label = f"{r} (zastąpione)" if superseded(d) else r
        out.append(f"| {label} | {_joined(des[r])} | {_joined(at[r])} | {_joined(ver[r])} | {_joined(tests[r].direct)} | {_joined(tests[r].indirect)} | {_joined(mods[r])} |")
    out += ["", "## Wstecz: scenariusz → wymagania", "", "| AT | Status | REQ |", "|---|---|---|"]
    for s in sorted(c.scenarios, key=lambda s: s.at):
        status = "confirmed" if s.confirmed else next((t[1:] for t in s.tags if t in SCENARIO_STATUSES), "?")
        out.append(f"| {s.at} | {status} | {_joined(scenario_reqs(s))} |")
    out += ["", "## Wstecz: decyzja projektowa → wymagania", "", "| DES | REQ |", "|---|---|"]
    for k, d in sorted(rows(c, "DES").items()):
        out.append(f"| {k}{' (wycofane)' if withdrawn(d) else ''} | {_joined(links(d, 'REQ'))} |")
    out += ["", "## Wstecz: test → ID", "", "| Test | Plik | ID |", "|---|---|---|"]
    out += [f"| `{n}` | {f} | {test_id(n) or '—'} |" for n, f in sorted(c.tests)] or ["| — | — | — |"]
    out += ["", "## Wstecz: moduł → ID", "", "| Moduł | Trace |", "|---|---|"]
    out += [f"| `{m}` | {_joined(ids or [])} |" for m, ids in sorted(c.modules.items())] or ["| — | — |"]
    review = indirect_only(c)
    out += ["", "## Do przeglądu: REQ tylko z testami pośrednimi", ""]
    out += (["| REQ | Testy pośrednie |", "|---|---|"] + [f"| {r} | {_joined(review[r])} |" for r in sorted(review)]
            if review else ["- brak"])
    out += ["", "## Ostrzeżenia", ""] + ([f"- {w}" for w in warnings] or ["- brak"])
    return "\n".join(out) + "\n"
