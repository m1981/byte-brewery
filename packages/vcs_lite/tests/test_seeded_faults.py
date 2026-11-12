"""One corpus with seeded faults: each verification rule reports exactly its own faults (PW-17, step F1.3).

A small synthetic project — documents, scenarios, tests, modules, coverage register and executed lines — built twice
by one builder: clean, and with faults seeded for every rule. The clean corpus keeps every rule silent, so a rule that
reports its faults in the seeded one reports them because of the faults, not because of noise. Each seeded fault trips
only its own rule. REQ-VCS-207 (the matrix) has no fault to seed: it renders the corpus, the rules judge it.
Plan: DESIGN.md, „Fala 1 planu naprawczego — korpus z zasianymi błędami” (VER-VCS-014, VER-VCS-026).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from test_traceability import _corpus
from verification import trace_rules as rules
from verification.corpus import Corpus
from verification.coverage_gaps import analyse, parse_register
from verification.doc_links import LINKABLE_SUFFIXES, check, exceptions_from
from verification.oracle_rules import tests_without_oracle

START = "PROMPT-STARTOWY.md"
MODULE = "vcs_lite/core.py"
NOT_EXECUTED = "# niewykonana"   # a line with this marker is missing from the executed lines


@dataclass(frozen=True)
class Part:
    """A file of the corpus: its clean text and what the seeded corpus appends to it."""
    clean: str
    seeded: str = ""

    def text(self, seeded: bool) -> str:
        return self.clean + (self.seeded if seeded else "")


# ---------- the corpus: clean text, seeded faults appended ----------

SPEC = Part(
    "# Spec\n\n"
    "Projekt: [DESIGN](DESIGN.md#projekt), scenariusze: [ACCEPTANCE](ACCEPTANCE.feature), luki: [rejestr](POKRYCIE.md).\n\n"
    "| REQ-VCS-001 | Dodawanie. | Potwierdzone | DEC-VCS-001 |\n"
    "| REQ-VCS-002 | Zatwierdzanie. | Potwierdzone | DEC-VCS-001 |\n"
    "| DEC-VCS-001 | Decyzja. | Źródło |\n"
    "| VER-VCS-001 | REQ-VCS-002 | test | — |\n",
    "| REQ-VCS-003 | Wysyłanie. | Potwierdzone | DEC-VCS-001 |\n"            # 202: neither AT nor VER, no DES
    "| REQ-VCS-004 | ZASTĄPIONE przez REQ-VCS-001. | x |\n"                  # 208: a test names it
    "| VER-VCS-002 | ręcznie | test | — |\n"                                  # 203: points to nothing
    "\nSkrót: REQ-VCS-001, 002. Odwołanie: DEC-VCS-009.\n"                    # 201: shorthand, undefined ID
    "Odsyłacze: [brak](BRAK.md), [kotwica](DESIGN.md#nie-ma).\n",            # 209: missing file, missing anchor
)
DESIGN = Part(
    "# Design\n\n## Projekt\n\n"
    "| DES-VCS-001 | Moduł. | REQ-VCS-001–002 |\n",
    "| DEC-VCS-001 | Druga definicja. | REQ-VCS-001 |\n"                        # 200: defined in SPEC too
    "| DES-VCS-002 | Bez powiązań. | sekcja |\n"                               # 203: points to nothing
    "| DES-VCS-003 | WYCOFANE. | REQ-VCS-001 |\n"                              # 208: a test names it
    "| DES-VCS-004 | Moduł. | DEC-VCS-001 |\n",                               # 208: a test names it, no REQ
)
FEATURE = Part(
    "  @AT_VCS_001 @confirmed @REQ_VCS_001\n  Scenario: Dodawanie\n    Given x\n",
    "  @AT_VCS_002 @proposal\n  Scenario: Bez wymagania\n    Given y\n"       # 203: no REQ tag
    "  @AT_VCS_003 @confirmed @REQ_VCS_002\n  Scenario: Zatwierdzanie\n    Given z\n",   # 205: no test
)
TEST_CORE = Part(
    "def _sprawdz_zatwierdzenie():\n    assert zatwierdz() == 2\n\n\n"
    "def test_at_vcs_001_adds():\n    assert dodaj() == 1\n\n\n"
    "def test_req_vcs_002_commits():\n    _sprawdz_zatwierdzenie()\n",
)
TEST_EXTRA = Part(
    "",
    "def _zapisz_w_logu(value):\n    print(value)\n\n\n"
    "def test_without_id():\n    assert dodaj() == 1\n\n\n"                        # 204: no ID
    "def test_des_vcs_099_unknown():\n    assert dodaj() == 1\n\n\n"              # 204: undefined ID
    "def test_req_vcs_004_superseded():\n    assert dodaj() == 1\n\n\n"           # 208: ZASTĄPIONE
    "def test_des_vcs_003_withdrawn():\n    assert dodaj() == 1\n\n\n"            # 208: WYCOFANE
    "def test_des_vcs_004_no_requirement():\n    assert dodaj() == 1\n\n\n"       # 208: no live REQ
    "def test_req_vcs_001_only_runs():\n    dodaj()\n\n\n"                         # 211: no oracle
    "def test_req_vcs_002_only_logs():\n    _zapisz_w_logu(zatwierdz())\n",       # 211: helper without oracle
)
CORE = Part(
    '"""Rdzeń.\n\nTrace: DES-VCS-001\n"""\n\n\n'
    "def dodaj():\n    return 1\n\n\n"
    "def zatwierdz():\n    return 2\n",
    "\n\ndef rzadka():\n    return 3  " + NOT_EXECUTED + "\n\n\n"                # 210: referenced below, a gap
    'WYWOLANIA = {"rzadka": rzadka}\n\n\n'
    "def zapomniana():\n    return 4  " + NOT_EXECUTED + "\n",                   # 210: no reference, dead candidate
)
SEEDED_MODULES = {                                                               # 206: absent in the clean corpus
    "bez_trace.py": '"""Bez linii śledzenia."""\n',
    "pusty_trace.py": '"""Pusty.\n\nTrace: brak\n"""\n',
    "zly_trace.py": '"""Zły.\n\nTrace: DES-VCS-098\n"""\n',
}
REGISTER = Part(
    "# Rejestr\n\n| Symbol | Kategoria | Uzasadnienie | Dowód |\n|---|---|---|---|\n",
    "| `vcs_lite/core.py:zatwierdz` | INNA | Powód. | Krok 1 |\n",             # 210: unknown category
)
PROMPT = Part("# Start\n\n[Specyfikacja](SPEC.md)\n")
STALE_DOC = "# Stary\n"                                                          # 209: no link leads here

# ---------- what each rule reports on the seeded corpus ----------

EXPECTED = {
    "REQ-VCS-200": ["DEC-VCS-001 zdefiniowane 2 razy: SPEC.md, DESIGN.md"],
    "REQ-VCS-201": ["skrót niedozwolony w SPEC.md: „REQ-VCS-001, 002”",
                    "odwołanie do niezdefiniowanego DEC-VCS-009 w SPEC.md"],
    "REQ-VCS-202": ["REQ-VCS-003 nie ma AT ani VER",
                    "REQ-VCS-003 nie ma DES (ani wyjątku „bez DES: <powód>”)"],
    "REQ-VCS-203": ["AT-VCS-002 nie ma tagu REQ",
                    "VER-VCS-002 nie wskazuje żadnego REQ ani DEC",
                    "DES-VCS-002 nie wskazuje żadnego REQ ani DEC"],
    "REQ-VCS-204": ["test_extra.py::test_without_id nie zaczyna się od ID (np. test_req_vcs_005_…)",
                    "test_extra.py::test_des_vcs_099_unknown wskazuje niezdefiniowane DES-VCS-099"],
    "REQ-VCS-205": ["AT-VCS-003 (@confirmed) nie ma testu test_at_vcs_003_…"],
    "REQ-VCS-206": ["vcs_lite/bez_trace.py: docstring modułu nie ma linii „Trace: …”",
                    "vcs_lite/pusty_trace.py: linia „Trace:” nie zawiera żadnego ID",
                    "vcs_lite/zly_trace.py: Trace wskazuje niezdefiniowane DES-VCS-098"],
    "REQ-VCS-208": ["test_extra.py::test_req_vcs_004_superseded: REQ-VCS-208: REQ-VCS-004 jest ZASTĄPIONE",
                    "test_extra.py::test_des_vcs_003_withdrawn: REQ-VCS-208: DES-VCS-003 jest WYCOFANE",
                    "test_extra.py::test_des_vcs_004_no_requirement: REQ-VCS-208: DES-VCS-004 nie prowadzi do obowiązującego REQ"],
    "REQ-VCS-209": ["SPEC.md: REQ-VCS-209: odsyłacz „BRAK.md” wskazuje nieistniejący plik",
                    "SPEC.md: REQ-VCS-209: kotwica „DESIGN.md#nie-ma” nie ma nagłówka",
                    f"STARY.md: REQ-VCS-209: plik nieosiągalny od {START}"],
    "REQ-VCS-210": ["vcs_lite/core.py:zatwierdz: REQ-VCS-210: błąd rejestru: nieznana kategoria „INNA”",
                    "vcs_lite/core.py:rzadka: REQ-VCS-210: luka bez rozstrzygnięcia",
                    "vcs_lite/core.py:zapomniana: REQ-VCS-210: kandydat na kod martwy"],
    "REQ-VCS-211": ["test_extra.py::test_req_vcs_001_only_runs: REQ-VCS-211: test nie ma wyroczni",
                    "test_extra.py::test_req_vcs_002_only_logs: REQ-VCS-211: test nie ma wyroczni"],
}
TRACEABILITY_RULES = ["REQ-VCS-200", "REQ-VCS-201", "REQ-VCS-202", "REQ-VCS-203", "REQ-VCS-204", "REQ-VCS-205",
                      "REQ-VCS-206"]                                             # VER-VCS-014; 207 has no fault
VERIFICATION_RULES = ["REQ-VCS-208", "REQ-VCS-209", "REQ-VCS-210", "REQ-VCS-211"]   # VER-VCS-026


# ---------- the builder ----------

@dataclass(frozen=True)
class Project:
    corpus: Corpus                    # documents, scenarios, tests and modules read by corpus.load_corpus
    docs: dict[str, str]              # docs/ path -> text
    tests: dict[str, str]             # tests/ path -> text
    sources: dict[str, str]           # "vcs_lite/…" -> text
    executed: dict[str, set[int]]     # "vcs_lite/…" -> executed lines


def build(tmp_path: Path, seeded: bool) -> Project:
    tests = {name: text for name, text in (("test_core.py", TEST_CORE.text(seeded)),
                                           ("test_extra.py", TEST_EXTRA.text(seeded))) if text}
    modules = {"core.py": CORE.text(seeded)} | (SEEDED_MODULES if seeded else {})
    spec, design, feature = SPEC.text(seeded), DESIGN.text(seeded), FEATURE.text(seeded)
    corpus = _corpus(tmp_path, spec=spec, design=design, feature=feature, tests=tests, modules=modules)
    docs = {START: PROMPT.text(seeded), "SPEC.md": spec, "DESIGN.md": design, "ACCEPTANCE.feature": feature,
            "POKRYCIE.md": REGISTER.text(seeded)} | ({"STARY.md": STALE_DOC} if seeded else {})
    sources = {f"vcs_lite/{name}": text for name, text in modules.items()}
    executed = {module: {n for n, line in enumerate(text.splitlines(), 1) if not line.endswith(NOT_EXECUTED)}
                for module, text in sources.items()}
    return Project(corpus, docs, tests, sources, executed)


def _doc_findings(p: Project) -> list[str]:
    texts = {path: text for path, text in p.docs.items() if path.endswith(LINKABLE_SUFFIXES)}
    report = check(set(p.docs), texts, START, exceptions_from(p.docs["DESIGN.md"]))
    return report.errors + report.warnings


def _gap_findings(p: Project) -> list[str]:
    texts = [*p.sources.values(), *p.tests.values()]
    return analyse(p.executed, p.sources, texts, parse_register(p.docs["POKRYCIE.md"])).messages()


RULES: dict[str, Callable[[Project], list[str]]] = {
    "REQ-VCS-200": lambda p: rules.check_200(p.corpus),
    "REQ-VCS-201": lambda p: rules.check_201(p.corpus),
    "REQ-VCS-202": lambda p: rules.check_202(p.corpus),
    "REQ-VCS-203": lambda p: rules.check_203(p.corpus),
    "REQ-VCS-204": lambda p: rules.check_204(p.corpus),
    "REQ-VCS-205": lambda p: rules.check_205(p.corpus),
    "REQ-VCS-206": lambda p: rules.check_206(p.corpus),
    "REQ-VCS-208": lambda p: rules.check_208(p.corpus),
    "REQ-VCS-209": _doc_findings,
    "REQ-VCS-210": _gap_findings,
    "REQ-VCS-211": lambda p: tests_without_oracle(p.tests),
}


@pytest.fixture(scope="module")
def seeded(tmp_path_factory) -> Project:
    return build(tmp_path_factory.mktemp("seeded"), seeded=True)


@pytest.fixture(scope="module")
def clean(tmp_path_factory) -> Project:
    return build(tmp_path_factory.mktemp("clean"), seeded=False)


def _reports(rule: str, project: Project, expected: list[str]) -> None:
    found = RULES[rule](project)
    assert sorted(found) == sorted(expected), f"\n{rule}:\n" + "\n".join(found)


# ---------- the rules on the corpus ----------

@pytest.mark.parametrize("rule", TRACEABILITY_RULES)
def test_ver_vcs_014_seeded_corpus_trips_each_traceability_rule(seeded, rule):
    _reports(rule, seeded, EXPECTED[rule])


@pytest.mark.parametrize("rule", TRACEABILITY_RULES)
def test_ver_vcs_014_clean_corpus_keeps_each_traceability_rule_silent(clean, rule):
    _reports(rule, clean, [])


@pytest.mark.parametrize("rule", VERIFICATION_RULES)
def test_ver_vcs_026_seeded_corpus_trips_each_verification_rule(seeded, rule):
    _reports(rule, seeded, EXPECTED[rule])


@pytest.mark.parametrize("rule", VERIFICATION_RULES)
def test_ver_vcs_026_clean_corpus_keeps_each_verification_rule_silent(clean, rule):
    _reports(rule, clean, [])


def test_ver_vcs_026_every_rule_has_seeded_faults():
    """Every rule REQ-VCS-200–211 but the matrix (207) is in the corpus, each with at least one fault."""
    expected_rules = [f"REQ-VCS-{n}" for n in range(200, 212) if n != 207]
    assert TRACEABILITY_RULES + VERIFICATION_RULES == expected_rules == list(EXPECTED) == list(RULES)
    assert all(EXPECTED[rule] for rule in expected_rules)
