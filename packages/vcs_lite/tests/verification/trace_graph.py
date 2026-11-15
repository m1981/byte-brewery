"""Relations between IDs in a corpus: status of a definition, links, and REQ -> scenarios, design, tests, modules.

Shared by the rules and the matrix, so neither depends on the other. Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from verification.corpus import Corpus, Definition, Scenario, expand_refs, test_id


def rows(c: Corpus, prefix: str) -> dict[str, Definition]:
    """First definition of every ID with the prefix, e.g. "REQ"."""
    return {k: v[0] for k, v in c.definitions.items() if k.startswith(prefix + "-")}


def cells(d: Definition) -> list[str]:
    return [x.strip() for x in d.text.strip().strip("|").split(" | ")]


def superseded(d: Definition) -> bool:
    """Status word must open the description cell; a mention elsewhere does not count."""
    return cells(d)[1].startswith("ZASTĄPIONE")


def withdrawn(d: Definition) -> bool:
    return cells(d)[1].startswith("WYCOFANE")


RETIREMENT_WORDS = ("ZASTĄPIONE", "WYCOFANE")


def retirement(d: Definition) -> str | None:
    """ZASTĄPIONE or WYCOFANE when a table row opens its description with it; None otherwise, also for headings and scenarios."""
    if not d.text.startswith("| "):
        return None
    return next((word for word in RETIREMENT_WORDS if cells(d)[1].startswith(word)), None)


def is_live_req(c: Corpus, id_: str) -> bool:
    """A defined REQ that is neither superseded nor withdrawn."""
    defs = c.definitions.get(id_)
    return id_.startswith("REQ-") and bool(defs) and retirement(defs[0]) is None


def des_exception(d: Definition) -> bool:
    """„bez DES: <powód>” counts only outside the description cell."""
    return any("bez DES:" in x for x in cells(d)[2:])


def links(d: Definition, prefix: str) -> set[str]:
    return {i for i in expand_refs(d.text) if i.startswith(prefix + "-") and i != d.id}


def scenario_reqs(s: Scenario) -> list[str]:
    """REQs tagged on a scenario (@REQ_VCS_nnn), in tag order."""
    return ["REQ-VCS-" + t.removeprefix("@REQ_VCS_") for t in s.tags if t.startswith("@REQ_VCS_")]


def req_to_at(c: Corpus) -> dict[str, set[str]]:
    out = defaultdict(set)
    for s in c.scenarios:
        for r in scenario_reqs(s):
            out[r].add(s.at)
    return out


def req_to(c: Corpus, prefix: str) -> dict[str, set[str]]:
    out = defaultdict(set)
    for id_, d in rows(c, prefix).items():
        if prefix == "DES" and withdrawn(d):
            continue
        for r in links(d, "REQ"):
            out[r].add(id_)
    return out


def module_ids(c: Corpus) -> dict[str, set[str]]:
    """REQ -> modules, directly or through a DES the module traces to."""
    des_req = {k: links(v, "REQ") for k, v in rows(c, "DES").items()}
    out = defaultdict(set)
    for mod, ids in c.modules.items():
        for i in ids or []:
            for r in ({i} if i.startswith("REQ-") else des_req.get(i, set())):
                out[r].add(mod)
    return out


def covered_reqs(c: Corpus, id_: str) -> set[str]:
    """REQs that an ID (named by a test) stands for: itself, AT tags, or a link in either definition."""
    if id_.startswith("REQ-"):
        return {id_}
    reqs = {r for s in c.scenarios if s.at == id_ for r in scenario_reqs(s)}
    for d in c.definitions.get(id_, []):
        reqs |= links(d, "REQ")
    reqs |= {r for r, d in rows(c, "REQ").items() if id_ in expand_refs(d.text)}
    return reqs


@dataclass
class ReqTests:
    """Tests of one REQ (REQ-VCS-212): named by the REQ or an AT tagged with it, and named by any other linked ID."""

    direct: set[str] = field(default_factory=set)
    indirect: set[str] = field(default_factory=set)


def _names_req(c: Corpus, id_: str, req: str) -> bool:
    """The ID is the REQ itself or an AT tagged with it (a direct test, REQ-VCS-212)."""
    return id_ == req or any(s.at == id_ and req in scenario_reqs(s) for s in c.scenarios)


def req_to_tests(c: Corpus) -> dict[str, ReqTests]:
    out = defaultdict(ReqTests)
    for name, _ in c.tests:
        tid = test_id(name)
        for r in covered_reqs(c, tid) if tid else set():
            (out[r].direct if _names_req(c, tid, r) else out[r].indirect).add(name)
    return out


def indirect_only(c: Corpus) -> dict[str, set[str]]:
    """Live REQs without a direct test but with an indirect one -> those tests (REQ-VCS-212)."""
    return {r: t.indirect for r, t in req_to_tests(c).items()
            if is_live_req(c, r) and not t.direct and t.indirect}
