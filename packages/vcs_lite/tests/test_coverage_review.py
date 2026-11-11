"""REQ-VCS-210: the coverage review tool with a fake runner — commands, exit codes, report (DES-VCS-087)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from verification.coverage_data import FileCoverage, read_json_report
from verification.coverage_gaps import Finding, GapReport, Result

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("coverage_review", TOOLS / "coverage_review.py")
coverage_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage_review)

MODULE_TEXT = '"""Doc."""\n\ndef used():\n    return 1\n\ndef unused():\n    return 2\n'
HEADER = "| Symbol | Kategoria | Uzasadnienie | Dowód |\n|---|---|---|---|\n"


@pytest.fixture
def root(tmp_path) -> Path:
    r = tmp_path / "kopia" / "packages" / "vcs_lite"
    for d in ("src/vcs_lite", "tests", "tools", "docs"):
        (r / d).mkdir(parents=True)
    (r / "src" / "vcs_lite" / "__init__.py").write_text("", encoding="utf-8")
    (r / "src" / "vcs_lite" / "m.py").write_text(MODULE_TEXT, encoding="utf-8")
    (r / "tests" / "test_m.py").write_text("from vcs_lite import m\n\ndef test_req_vcs_001_x():\n    assert m.used()\n", encoding="utf-8")
    (r / "docs" / "POKRYCIE.md").write_text("# R\n\n" + HEADER, encoding="utf-8")
    (r / "pyproject.toml").write_text("", encoding="utf-8")
    return r


class FakeRun:
    """Stands in for the processes: records each call, answers pytest with a code, writes the JSON report on request."""

    def __init__(self, pytest_code: int, executed: list[int]):
        self.pytest_code, self.executed, self.calls = pytest_code, executed, []

    def __call__(self, cmd, cwd, env, log):
        self.calls.append((cmd, cwd, env, log))
        log.write_text("log\n", encoding="utf-8")
        if "pytest" in cmd:
            return self.pytest_code
        out = Path(cmd[cmd.index("-o") + 1])
        missing = sorted({1, 3, 4, 6, 7} - set(self.executed))
        out.write_text(json.dumps({"files": {"src/vcs_lite/m.py": {
            "executed_lines": self.executed, "missing_lines": missing,
            "summary": {"num_statements": 5, "num_partial_branches": 0}}}}), encoding="utf-8")
        return 0


def _main(root: Path, out: Path, run: FakeRun) -> int:
    return coverage_review.main(["--root", str(root), "--out", str(out), "--version", "abc123"], run=run, clock=iter([10.0, 22.5]).__next__)


@pytest.mark.parametrize("pytest_code, executed, exit_code, json_requested", [
    (0, [1, 3, 4, 6, 7], 0, True),     # suite passed, nothing left
    (1, [1, 3, 4, 6, 7], 1, False),    # suite failed: gaps are not decided
    (0, [1, 3, 4, 6], 3, True),        # suite passed, unused() is a blocker
])
def test_des_vcs_087_exit_codes(root, tmp_path, pytest_code, executed, exit_code, json_requested):
    run = FakeRun(pytest_code, executed)
    assert _main(root, tmp_path / "out", run) == exit_code
    assert any("json" in cmd for cmd, *_ in run.calls) == json_requested
    assert (tmp_path / "out" / "raport.md").exists()


def test_des_vcs_087_invalid_arguments_exit_2(root, tmp_path):
    with pytest.raises(SystemExit) as no_root:
        coverage_review.main(["--out", str(tmp_path / "out"), "--version", "v"], run=FakeRun(0, []))
    with pytest.raises(SystemExit) as out_inside:
        coverage_review.main(["--root", str(root), "--out", str(root / "out"), "--version", "v"], run=FakeRun(0, []))
    assert (no_root.value.code, out_inside.value.code) == (2, 2)


def test_des_vcs_087_pytest_command_and_environment(root, tmp_path):
    run = FakeRun(0, [1, 3, 4, 6, 7])
    out = tmp_path / "out"
    _main(root, out, run)
    assert len(run.calls) == 2, run.calls
    (pytest_cmd, cwd, env, log), (json_cmd, *_rest) = run.calls
    assert pytest_cmd == [sys.executable, "-m", "coverage", "run", "--rcfile=pyproject.toml", f"--data-file={out / '.coverage'}",
                          "-m", "pytest", "-p", "no:cacheprovider", "-q", "tests"]
    assert (cwd, env["PYTHONPATH"], log) == (root, "src", out / "pytest.log")
    assert json_cmd == [sys.executable, "-m", "coverage", "json", "--rcfile=pyproject.toml", f"--data-file={out / '.coverage'}",
                        "-o", str(out / "coverage.json")]


def test_des_vcs_087_report_sections_are_complete_and_sorted():
    findings = (Finding("vcs_lite/b.py:z", Result.UNRESOLVED), Finding("vcs_lite/a.py:y", Result.UNRESOLVED),
                Finding("vcs_lite/a.py:dead", Result.DEAD_CANDIDATE), Finding("vcs_lite/a.py:x", Result.REGISTERED, "ANALIZA"),
                Finding("vcs_lite/a.py:old", Result.STALE, "funkcja wykonana"),
                Finding("vcs_lite/a.py:bad", Result.REGISTER_ERROR, "pusty dowód"))
    coverage = {"vcs_lite/b.py": FileCoverage(frozenset({1}), frozenset({2, 3}), 3, 1),
                "vcs_lite/a.py": FileCoverage(frozenset({1, 2}), frozenset(), 2, 0)}
    text = coverage_review.render_report(GapReport(findings), coverage, version="abc123", scope="pełna suita", seconds=12.5)
    headings = ["# Raport pokrycia — REQ-VCS-210", "## Błędy rejestru (blokują)", "## Luki bez rozstrzygnięcia (blokują)",
                "## Kandydaci na kod martwy (blokują)", "## Luki zarejestrowane", "## Wpisy nieaktualne", "## Moduły"]
    assert [h for h in headings if h not in text] == []
    assert [text.index(h) for h in headings] == sorted(text.index(h) for h in headings)
    for line in ("- Wersja: abc123", "- Zakres: pełna suita", "- Czas przebiegu: 12.5 s", "- Blokady: 4",
                 "- vcs_lite/a.py:bad: REQ-VCS-210: błąd rejestru: pusty dowód",
                 "- vcs_lite/a.py:x: REQ-VCS-210: luka zarejestrowana: ANALIZA",
                 "| vcs_lite/a.py | 2 | 0 | 0 |\n| vcs_lite/b.py | 3 | 2 | 1 |"):
        assert line in text
    assert text.index("vcs_lite/a.py:y: ") < text.index("vcs_lite/b.py:z: ")


def test_des_vcs_087_adapter_reads_lines_from_a_data_file(tmp_path):
    coverage = pytest.importorskip("coverage")
    module = tmp_path / "src" / "vcs_lite" / "probe.py"
    module.parent.mkdir(parents=True)
    module.write_text("def f(x):\n    if x:\n        return 1\n    return 2\n\ndef g():\n    return 3\n", encoding="utf-8")
    cov = coverage.Coverage(data_file=str(tmp_path / ".coverage"), config_file=False, branch=True, include=[str(module)])   # not the repo config
    cov.start()
    spec = importlib.util.spec_from_file_location("probe", module)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    probe.f(True)
    cov.stop()
    cov.json_report(outfile=str(tmp_path / "coverage.json"))
    report = read_json_report((tmp_path / "coverage.json").read_text(encoding="utf-8"))
    assert report == {"vcs_lite/probe.py": FileCoverage(frozenset({1, 2, 3, 6}), frozenset({4, 7}), 6, 1)}
