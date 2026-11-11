"""Traceability rules REQ-VCS-200..208: each check takes a corpus and returns its findings, empty when the rule holds.

Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

from verification.corpus import Corpus, test_id
from verification.trace_graph import (covered_reqs, des_exception, is_live_req, links, req_to, req_to_at, retirement,
                                      rows, superseded)


def check_200(c: Corpus) -> list[str]:
    return [f"{k} zdefiniowane {len(v)} razy: {', '.join(d.source for d in v)}" for k, v in sorted(c.definitions.items()) if len(v) > 1]


def check_201(c: Corpus) -> list[str]:
    errors = [f"skrót niedozwolony w {src}: „{txt}”" for txt, src in c.shorthands]
    errors += sorted({f"odwołanie do niezdefiniowanego {i} w {src}" for i, src in c.references if i not in c.definitions})
    return errors


def check_202(c: Corpus) -> list[str]:
    errors = []
    at, ver, des = req_to_at(c), req_to(c, "VER"), req_to(c, "DES")
    for r, d in sorted(rows(c, "REQ").items()):
        if superseded(d):
            continue
        if not at[r] and not ver[r]:
            errors.append(f"{r} nie ma AT ani VER")
        if not des[r] and not des_exception(d):
            errors.append(f"{r} nie ma DES (ani wyjątku „bez DES: <powód>”)")
    return errors


def check_203(c: Corpus) -> list[str]:
    errors = [f"{s.at} nie ma tagu REQ" for s in c.scenarios if not any(t.startswith("@REQ_VCS_") for t in s.tags)]
    for prefix in ("VER", "DES"):
        for k, d in sorted(rows(c, prefix).items()):
            if not (links(d, "REQ") | links(d, "DEC")):
                errors.append(f"{k} nie wskazuje żadnego REQ ani DEC")
    return errors


def check_204(c: Corpus) -> list[str]:
    errors = []
    for name, file in c.tests:
        tid = test_id(name)
        if tid is None:
            errors.append(f"{file}::{name} nie zaczyna się od ID (np. test_req_vcs_005_…)")
        elif tid not in c.definitions:
            errors.append(f"{file}::{name} wskazuje niezdefiniowane {tid}")
    return errors


def check_205(c: Corpus) -> list[str]:
    tested = {test_id(n) for n, _ in c.tests}
    return [f"{s.at} (@confirmed) nie ma testu test_{s.at.lower().replace('-', '_')}_…" for s in c.scenarios if s.confirmed and s.at not in tested]


def check_206(c: Corpus) -> list[str]:
    errors = []
    for mod, ids in sorted(c.modules.items()):
        if ids is None:
            errors.append(f"{mod}: docstring modułu nie ma linii „Trace: …”")
        elif not ids:
            errors.append(f"{mod}: linia „Trace:” nie zawiera żadnego ID")
        else:
            errors += [f"{mod}: Trace wskazuje niezdefiniowane {i}" for i in ids if i not in c.definitions]
    return errors


def check_208(c: Corpus) -> list[str]:
    """A test whose ID is retired, or leads to no live REQ, checks behaviour nobody requires any more (DES-VCS-083).

    Tests without an ID or with an undefined one belong to REQ-VCS-204 and are not reported twice.
    """
    errors = []
    for name, file in c.tests:
        tid = test_id(name)
        if tid is None or tid not in c.definitions:
            continue
        place = f"{file}::{name}: REQ-VCS-208: {tid}"
        status = retirement(c.definitions[tid][0])
        if status:
            errors.append(f"{place} jest {status}")
        elif not any(is_live_req(c, r) for r in covered_reqs(c, tid)):
            errors.append(f"{place} nie prowadzi do obowiązującego REQ")
    return sorted(errors)
