"""Traceability tests: the real documents (REQ-VCS-200..207), the checker itself and its architecture (DES-VCS-082)."""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

from verification import trace_rules as rules
from verification.corpus import Corpus, expand_refs, load_corpus
from verification.trace_file import TDD_STARTED, expected_matrix, trace_mismatch
from verification.trace_graph import indirect_only, req_to_tests
from verification.trace_matrix import render_matrix

ROOT = Path(__file__).resolve().parents[1]
DOCS, SRC, TESTS = ROOT / "docs", ROOT / "src" / "vcs_lite", ROOT / "tests"


@pytest.fixture(scope="module")
def corpus() -> Corpus:
    return load_corpus(DOCS, SRC, TESTS)


def _ok(errors: list[str]) -> None:
    assert not errors, "\n" + "\n".join(errors)


# ---------- rules on the real documents ----------

def test_req_vcs_200_each_id_defined_once(corpus):
    _ok(rules.check_200(corpus))


def test_req_vcs_201_references_are_full_and_resolve(corpus):
    _ok(rules.check_201(corpus))


def test_req_vcs_202_forward_req_to_verification_and_design(corpus):
    _ok(rules.check_202(corpus))


def test_req_vcs_203_backward_from_documents(corpus):
    _ok(rules.check_203(corpus))


def test_req_vcs_204_test_names_carry_ids(corpus):
    _ok(rules.check_204(corpus))


def test_req_vcs_205_confirmed_scenarios_have_tests(corpus):
    missing = rules.check_205(corpus)
    if TDD_STARTED:
        _ok(missing)


def test_req_vcs_206_modules_carry_trace(corpus):
    _ok(rules.check_206(corpus))


def test_req_vcs_208_tests_reach_a_live_requirement(corpus):
    _ok(rules.check_208(corpus))


def test_req_vcs_207_matrix_is_current():
    """Compares only: a stale or missing docs/TRACE.md fails with the generator command, nothing is written (DEC-VCS-145)."""
    mismatch = trace_mismatch(ROOT)
    _ok([mismatch] if mismatch else [])


# ---------- the checker on small synthetic documents ----------

SPEC = """\
| REQ-VCS-001 | Stage. | Potwierdzone | DEC-VCS-001 |
| REQ-VCS-002 | Commit. | Potwierdzone | DEC-VCS-001 |
| DEC-VCS-001 | Decyzja. | Źródło |
| VER-VCS-001 | REQ-VCS-002 | test | — |
"""
DESIGN = "| DES-VCS-001 | Moduł. | REQ-VCS-001–002 |\n"
FEATURE = "  @AT_VCS_001 @confirmed @REQ_VCS_001\n  Scenario: Stage\n    Given x\n"


def _corpus(tmp_path, spec=SPEC, design=DESIGN, feature=FEATURE, tests=None, modules=None):
    docs, src, tst = tmp_path / "docs", tmp_path / "src" / "vcs_lite", tmp_path / "tests"
    for d in (docs, src, tst):
        d.mkdir(parents=True)
    (docs / "SPEC.md").write_text(spec, encoding="utf-8")
    (docs / "DESIGN.md").write_text(design, encoding="utf-8")
    (docs / "ACCEPTANCE.feature").write_text(feature, encoding="utf-8")
    for name, body in (tests or {}).items():
        (tst / name).write_text(body, encoding="utf-8")
    for name, body in (modules or {}).items():
        (src / name).write_text(body, encoding="utf-8")
    return load_corpus(docs, src, tst)


def test_req_vcs_201_checker_expands_en_dash_ranges():
    assert expand_refs("REQ-VCS-005–007") == ["REQ-VCS-005", "REQ-VCS-006", "REQ-VCS-007"]


def test_req_vcs_201_checker_rejects_bare_number_lists(tmp_path):
    c = _corpus(tmp_path, design="| DES-VCS-001 | Moduł. | REQ-VCS-001, 002 |\n")
    assert any("skrót niedozwolony" in e for e in rules.check_201(c))


def test_req_vcs_201_checker_reports_undefined_reference(tmp_path):
    c = _corpus(tmp_path, design="| DES-VCS-001 | Moduł. | REQ-VCS-009 |\n")
    assert "odwołanie do niezdefiniowanego REQ-VCS-009 w DESIGN.md" in rules.check_201(c)


def test_req_vcs_200_checker_reports_duplicate_definition(tmp_path):
    c = _corpus(tmp_path, spec=SPEC + "| REQ-VCS-001 | Drugi raz. | x |\n")
    assert rules.check_200(c) == ["REQ-VCS-001 zdefiniowane 2 razy: SPEC.md, SPEC.md"]


def test_req_vcs_202_checker_accepts_full_coverage(tmp_path):
    assert rules.check_202(_corpus(tmp_path)) == []


def test_req_vcs_202_checker_reports_req_without_design(tmp_path):
    c = _corpus(tmp_path, design="| DES-VCS-001 | Moduł. | REQ-VCS-001 |\n")
    assert rules.check_202(c) == ["REQ-VCS-002 nie ma DES (ani wyjątku „bez DES: <powód>”)"]


def test_req_vcs_202_checker_ignores_withdrawn_design(tmp_path):
    c = _corpus(tmp_path, design="| DES-VCS-001 | WYCOFANE. | REQ-VCS-001–002 |\n")
    assert len(rules.check_202(c)) == 2


def test_req_vcs_203_checker_reports_design_without_link(tmp_path):
    c = _corpus(tmp_path, design=DESIGN + "| DES-VCS-002 | Bez powiązań. | sekcja |\n")
    assert rules.check_203(c) == ["DES-VCS-002 nie wskazuje żadnego REQ ani DEC"]


def test_req_vcs_204_checker_rejects_test_without_id(tmp_path):
    c = _corpus(tmp_path, tests={"test_x.py": "def test_something():\n    pass\n"})
    assert rules.check_204(c) == ["test_x.py::test_something nie zaczyna się od ID (np. test_req_vcs_005_…)"]


def test_req_vcs_205_checker_reports_confirmed_scenario_without_test(tmp_path):
    assert rules.check_205(_corpus(tmp_path)) == ["AT-VCS-001 (@confirmed) nie ma testu test_at_vcs_001_…"]
    c = _corpus(tmp_path / "b", tests={"test_a.py": "def test_at_vcs_001_stage():\n    pass\n"})
    assert rules.check_205(c) == []


def test_req_vcs_206_checker_requires_trace_line(tmp_path):
    c = _corpus(tmp_path, modules={"a.py": '"""No trace."""\n', "b.py": '"""Ok.\n\nTrace: DES-VCS-001\n"""\n'})
    assert rules.check_206(c) == ["vcs_lite/a.py: docstring modułu nie ma linii „Trace: …”"]


def test_req_vcs_202_checker_reads_status_only_from_description_start(tmp_path):
    design = "| DES-VCS-001 | Opis wspomina słowo WYCOFANE w środku. | REQ-VCS-001–002 |\n"
    spec = SPEC.replace("| REQ-VCS-002 | Commit. |", "| REQ-VCS-002 | Reguła o wyjątku „bez DES: <powód>”. |")
    assert rules.check_202(_corpus(tmp_path, spec=spec, design=design)) == []
    c = _corpus(tmp_path / "b", spec=spec, design="| DES-VCS-001 | Moduł. | REQ-VCS-001 |\n")
    assert rules.check_202(c) == ["REQ-VCS-002 nie ma DES (ani wyjątku „bez DES: <powód>”)"]


def test_req_vcs_207_matrix_links_tests_through_referenced_ids(tmp_path):
    spec = SPEC.replace("| REQ-VCS-001 | Stage. |", "| REQ-VCS-001 | Stage według T-VCS-01. |") + "## T-VCS-01 — tabela\n\n| a | b |\n"
    c = _corpus(tmp_path, spec=spec, tests={"test_s.py": "def test_t_vcs_01_row():\n    pass\n"})
    assert req_to_tests(c)["REQ-VCS-001"].indirect == {"test_t_vcs_01_row"}


def test_req_vcs_201_checker_resolves_ids_cited_in_the_manual_checklist(tmp_path):
    c = _corpus(tmp_path)
    (tmp_path / "docs" / "MANUAL-UI.md").write_text("| 1 | Krok. | REQ-VCS-001, AT-VCS-009 |\n", encoding="utf-8")
    c = load_corpus(tmp_path / "docs", tmp_path / "src" / "vcs_lite", tmp_path / "tests")
    assert "odwołanie do niezdefiniowanego AT-VCS-009 w MANUAL-UI.md" in rules.check_201(c)


# ---------- REQ-VCS-207: the matrix is compared by the test and written only by the generator ----------

TOOLS = ROOT / "tools"
_spec = importlib.util.spec_from_file_location("write_trace", TOOLS / "write_trace.py")
write_trace = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(write_trace)


def _state(path: Path) -> tuple[bytes, int] | None:
    """Bytes and modification time of a file, None when it is missing: what a check must leave untouched."""
    return (path.read_bytes(), path.stat().st_mtime_ns) if path.exists() else None


@pytest.mark.parametrize("content", [None, "# stara macierz\n"], ids=["missing", "stale"])
def test_req_vcs_207_stale_or_missing_matrix_fails_without_writing(tmp_path, content):
    _corpus(tmp_path)
    trace = tmp_path / "docs" / "TRACE.md"
    if content is not None:
        trace.write_text(content, encoding="utf-8")
    before = _state(trace)
    mismatch = trace_mismatch(tmp_path)
    assert mismatch is not None and mismatch.startswith("docs/TRACE.md: REQ-VCS-207: ")
    assert "python tools/write_trace.py" in mismatch
    assert ("brak pliku" if content is None else "plik nieaktualny") in mismatch
    assert _state(trace) == before


def test_req_vcs_207_generator_writes_the_matrix_and_is_idempotent(tmp_path, monkeypatch, capsys):
    _corpus(tmp_path)
    trace = tmp_path / "docs" / "TRACE.md"
    assert write_trace.main(["--root", str(tmp_path)]) == 0
    assert trace.is_file(), "generator nie zapisał docs/TRACE.md"
    assert trace.read_bytes() == expected_matrix(tmp_path).encode("utf-8")
    assert "| REQ-VCS-001 |" in trace.read_text(encoding="utf-8")
    assert "Plik generowany przez `tools/write_trace.py`" in trace.read_text(encoding="utf-8").splitlines()[2]
    assert trace_mismatch(tmp_path) is None
    first = _state(trace)
    monkeypatch.chdir(tmp_path)   # run from the package folder, without --root
    assert write_trace.main([]) == 0
    assert _state(trace) == first
    assert capsys.readouterr().out == "docs/TRACE.md: zapisano\ndocs/TRACE.md: bez zmian\n"


@pytest.mark.parametrize("where", ["empty", "absent"])
def test_des_vcs_040_generator_rejects_invalid_root_with_exit_2(tmp_path, where):
    root = tmp_path / "root"
    if where == "empty":
        root.mkdir()
    with pytest.raises(SystemExit) as invalid:
        write_trace.main(["--root", str(root)])
    assert invalid.value.code == 2
    assert not (root / "docs").exists()


# ---------- REQ-VCS-208: every test reaches a live requirement ----------

SPEC_WITH_TABLE = SPEC.replace("| REQ-VCS-001 | Stage. |", "| REQ-VCS-001 | Stage według T-VCS-01. |") + "## T-VCS-01 — tabela\n\n| a | b |\n"
RETIRED_SPEC = SPEC + "| REQ-VCS-003 | ZASTĄPIONE przez REQ-VCS-001. | x |\n| VER-VCS-002 | REQ-VCS-003 | test | — |\n"
RETIRED_DESIGN = DESIGN + "| DES-VCS-002 | WYCOFANE. | REQ-VCS-001 |\n| DES-VCS-003 | Moduł. | DEC-VCS-001 |\n"


def _with_test(tmp_path, name: str, spec: str = RETIRED_SPEC, design: str = RETIRED_DESIGN) -> Corpus:
    return _corpus(tmp_path, spec=spec, design=design, tests={"test_a.py": f"def {name}():\n    pass\n"})


def test_req_vcs_208_checker_reports_test_of_withdrawn_design(tmp_path):
    c = _with_test(tmp_path, "test_des_vcs_002_x")
    assert rules.check_208(c) == ["test_a.py::test_des_vcs_002_x: REQ-VCS-208: DES-VCS-002 jest WYCOFANE"]


def test_req_vcs_208_checker_reports_test_of_superseded_requirement(tmp_path):
    c = _with_test(tmp_path, "test_req_vcs_003_x")
    assert rules.check_208(c) == ["test_a.py::test_req_vcs_003_x: REQ-VCS-208: REQ-VCS-003 jest ZASTĄPIONE"]


def test_req_vcs_208_checker_reports_design_without_requirement(tmp_path):
    c = _with_test(tmp_path, "test_des_vcs_003_x")
    assert rules.check_208(c) == ["test_a.py::test_des_vcs_003_x: REQ-VCS-208: DES-VCS-003 nie prowadzi do obowiązującego REQ"]


def test_req_vcs_208_checker_reports_id_reaching_only_superseded_requirements(tmp_path):
    c = _with_test(tmp_path, "test_ver_vcs_002_x")
    assert rules.check_208(c) == ["test_a.py::test_ver_vcs_002_x: REQ-VCS-208: VER-VCS-002 nie prowadzi do obowiązującego REQ"]


@pytest.mark.parametrize("name", [
    "test_req_vcs_001_directly",           # the REQ itself
    "test_at_vcs_001_through_its_tag",     # @REQ_VCS_001 on the scenario
    "test_des_vcs_001_through_its_link",   # DES -> REQ
    "test_ver_vcs_001_through_its_link",   # VER -> REQ
    "test_t_vcs_01_named_by_a_requirement",  # the REQ row cites the table
])
def test_req_vcs_208_checker_accepts_every_kind_of_path(tmp_path, name):
    assert rules.check_208(_with_test(tmp_path, name, spec=SPEC_WITH_TABLE, design=DESIGN)) == []


def test_req_vcs_208_checker_leaves_undefined_ids_to_req_vcs_204(tmp_path):
    c = _with_test(tmp_path, "test_des_vcs_099_x")
    assert rules.check_208(c) == []
    assert rules.check_204(c) == ["test_a.py::test_des_vcs_099_x wskazuje niezdefiniowane DES-VCS-099"]


# ---------- REQ-VCS-212: direct and indirect tests ----------

SPLIT_TESTS = {"test_a.py": "".join(f"def {n}():\n    pass\n" for n in (
    "test_req_vcs_001_a",   # the REQ itself: direct
    "test_at_vcs_001_b",    # @REQ_VCS_001 on the scenario: direct for REQ-VCS-001
    "test_des_vcs_001_c",   # DES-VCS-001 -> REQ-VCS-001–002: indirect for both
    "test_ver_vcs_001_d",   # VER-VCS-001 -> REQ-VCS-002: indirect
    "test_ver_vcs_002_e",   # VER-VCS-002 -> REQ-VCS-003, which is superseded
))}


def _split_corpus(tmp_path) -> Corpus:
    return _corpus(tmp_path, spec=RETIRED_SPEC, tests=SPLIT_TESTS)


def test_req_vcs_212_tests_are_split_into_direct_and_indirect(tmp_path):
    split = req_to_tests(_split_corpus(tmp_path))
    assert (split["REQ-VCS-001"].direct, split["REQ-VCS-001"].indirect) == (
        {"test_req_vcs_001_a", "test_at_vcs_001_b"}, {"test_des_vcs_001_c"})
    assert (split["REQ-VCS-002"].direct, split["REQ-VCS-002"].indirect) == (
        set(), {"test_des_vcs_001_c", "test_ver_vcs_001_d"})


def test_req_vcs_212_review_lists_live_reqs_with_indirect_tests_only(tmp_path):
    assert indirect_only(_split_corpus(tmp_path)) == {"REQ-VCS-002": {"test_des_vcs_001_c", "test_ver_vcs_001_d"}}


def test_req_vcs_212_matrix_shows_both_columns_and_the_review_section(tmp_path):
    text = render_matrix(_split_corpus(tmp_path), [])
    assert "| REQ | DES | AT | VER | Testy bezpośrednie | Testy pośrednie | Moduły |" in text
    assert "| REQ-VCS-001 | DES-VCS-001 | AT-VCS-001 | — | test_at_vcs_001_b, test_req_vcs_001_a | test_des_vcs_001_c | — |" in text
    assert "| REQ-VCS-002 | DES-VCS-001 | — | VER-VCS-001 | — | test_des_vcs_001_c, test_ver_vcs_001_d | — |" in text
    review = text.index("## Do przeglądu: REQ tylko z testami pośrednimi")
    assert review < text.index("## Ostrzeżenia")
    assert text[review:].split("\n## ")[0].splitlines()[2:] == [
        "| REQ | Testy pośrednie |", "|---|---|", "| REQ-VCS-002 | test_des_vcs_001_c, test_ver_vcs_001_d |"]


def test_req_vcs_212_review_section_says_none_when_every_req_has_a_direct_test(tmp_path):
    c = _corpus(tmp_path, tests={"test_a.py": "def test_req_vcs_001_a():\n    pass\ndef test_req_vcs_002_b():\n    pass\n"})
    assert indirect_only(c) == {}
    text = render_matrix(c, [])
    assert "## Do przeglądu: REQ tylko z testami pośrednimi" in text
    review = text.index("## Do przeglądu: REQ tylko z testami pośrednimi")
    assert text[review:].split("\n## ")[0].splitlines()[2:] == ["- brak"]


# ---------- architecture of the checker (DES-VCS-082) ----------

VERIFICATION = TESTS / "verification"
EXPECTED_MODULES = {"corpus.py", "trace_graph.py", "trace_rules.py", "trace_matrix.py", "trace_file.py",
                    "oracle_rules.py", "doc_links.py", "doc_sources.py", "coverage_gaps.py", "coverage_data.py"}
FORBIDDEN_ROOTS = ("vcs_lite", "coverage")   # the product is read as text and AST; coverage only as a JSON report


def _imported_roots(tree: ast.AST) -> list[str]:
    """Top-level packages of absolute imports; relative imports stay inside the package."""
    roots = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots += [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.append(node.module.split(".")[0])
    return roots


def forbidden_imports(sources: dict[str, str]) -> list[str]:
    """Imports that break the dependency rule of DES-VCS-082, for module name -> source text."""
    return [f"verification/{name}: DES-VCS-082: importuje {root}"
            for name, text in sorted(sources.items())
            for root in _imported_roots(ast.parse(text))
            if root in FORBIDDEN_ROOTS]


def test_des_vcs_082_checker_reports_forbidden_imports():
    sources = {
        "a.py": "import vcs_lite.core.status\n",
        "b.py": "from coverage import Coverage\n",
        "coverage_data.py": "import coverage\n",
        "c.py": "import ast\nfrom . import corpus\nfrom pathlib import Path\n",
    }
    assert forbidden_imports(sources) == [
        "verification/a.py: DES-VCS-082: importuje vcs_lite",
        "verification/b.py: DES-VCS-082: importuje coverage",
        "verification/coverage_data.py: DES-VCS-082: importuje coverage",   # the adapter reads the JSON report instead
    ]


def test_des_vcs_082_verification_modules_import_neither_product_nor_coverage():
    sources = {p.name: p.read_text(encoding="utf-8") for p in VERIFICATION.glob("*.py")}
    assert EXPECTED_MODULES <= sources.keys(), f"brak modułów: {sorted(EXPECTED_MODULES - sources.keys())}"
    _ok(forbidden_imports(sources))
