"""REQ-VCS-210: the coverage review tool with a fake runner — commands, exit codes, report (DES-VCS-087), pinning (DES-VCS-088)."""

from __future__ import annotations

import importlib.util
import json
import os
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

import coverage
import pytest

from verification.coverage_data import FileCoverage, read_json_report
from verification.coverage_gaps import Finding, GapReport, Result

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("coverage_review", TOOLS / "coverage_review.py")
coverage_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage_review)

MODULE_TEXT = '"""Doc."""\n\ndef used():\n    return 1\n\ndef unused():\n    return 2\n'
HEADER = "| Symbol | Kategoria | Uzasadnienie | Dowód |\n|---|---|---|---|\n"
TREE = "0123456789abcdef0123456789abcdef01234567"   # what `git write-tree` printed before the export
SUMMARY = "5 passed in 1.23s"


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


ALL_LINES = [1, 3, 4, 6, 7]


def _json_report(executed: list[int]) -> str:
    missing = sorted(set(ALL_LINES) - set(executed))
    return json.dumps({"files": {"src/vcs_lite/m.py": {
        "executed_lines": executed, "missing_lines": missing,
        "summary": {"num_statements": 5, "num_partial_branches": 0}}}})


class FakeRun:
    """Stands in for the processes: records each call, answers pytest with a code, writes the JSON report on request.

    `json_code` is the exit code of `coverage json`; `json_written=False` makes it leave no report file;
    `json_text` replaces the written report. `pytest_log` is what pytest wrote, ending with its summary line.
    """

    def __init__(self, pytest_code: int, executed: list[int], json_code: int = 0, json_written: bool = True,
                 json_text: str | None = None, pytest_log: str = f"....\n{SUMMARY}\n"):
        self.pytest_code, self.executed, self.calls = pytest_code, executed, []
        self.json_code, self.json_written, self.json_text = json_code, json_written, json_text
        self.pytest_log = pytest_log

    def __call__(self, cmd, cwd, env, log):
        self.calls.append((cmd, cwd, env, log))
        if "pytest" in cmd:
            log.write_text(self.pytest_log, encoding="utf-8")
            return self.pytest_code
        log.write_text("log\n", encoding="utf-8")
        if self.json_written:
            text = _json_report(self.executed) if self.json_text is None else self.json_text
            Path(cmd[cmd.index("-o") + 1]).write_text(text, encoding="utf-8")
        return self.json_code


def _main(root: Path, out: Path, run: FakeRun, tree: str = TREE) -> int:
    return coverage_review.main(["--root", str(root), "--out", str(out), "--version", "abc123", "--tree", tree,
                                 "--repo", str(root)], run=run, clock=iter([10.0, 22.5]).__next__,
                                verify=lambda *_: [])   # the copy check has its own tests on real repositories


def _outcome(root: Path, out: Path, run: FakeRun) -> int | str:
    """The exit code, or the exception the tool let through: a crash is not a controlled exit."""
    try:
        return _main(root, out, run)
    except Exception as error:  # noqa: BLE001 - the test reports any crash as a wrong outcome
        return repr(error)


@pytest.mark.parametrize("pytest_code, executed, json_code, exit_code, json_requested", [
    (0, ALL_LINES, 0, 0, True),        # suite passed, nothing left
    (1, ALL_LINES, 0, 1, False),       # suite failed: gaps are not decided
    (0, [1, 3, 4, 6], 0, 3, True),     # suite passed, unused() is a blocker
    (0, ALL_LINES, 1, 4, True),        # suite passed, `coverage json` failed: measurement failure, gaps are not decided
])
def test_des_vcs_087_exit_codes(root, tmp_path, pytest_code, executed, json_code, exit_code, json_requested):
    run = FakeRun(pytest_code, executed, json_code)
    assert _outcome(root, tmp_path / "out", run) == exit_code
    assert any("json" in cmd for cmd, *_ in run.calls) == json_requested
    assert (tmp_path / "out" / "raport.md").exists()


def test_des_vcs_087_invalid_arguments_exit_2(root, tmp_path):
    with pytest.raises(SystemExit) as no_root:
        coverage_review.main(["--out", str(tmp_path / "out"), "--version", "v", "--tree", TREE, "--repo", str(root)], run=FakeRun(0, []))
    with pytest.raises(SystemExit) as out_inside:
        coverage_review.main(["--root", str(root), "--out", str(root / "out"), "--version", "v", "--tree", TREE, "--repo", str(root)],
                             run=FakeRun(0, []))
    assert (no_root.value.code, out_inside.value.code) == (2, 2)


@pytest.mark.parametrize("leftover", ["coverage.json", "sub/", ""])
def test_des_vcs_087_out_must_be_new_or_empty(root, tmp_path, leftover):
    out = tmp_path / "out"
    stale = out / leftover
    if leftover.endswith("/"):
        stale.mkdir(parents=True)
    elif leftover:
        out.mkdir()
        stale.write_text(_json_report(ALL_LINES), encoding="utf-8")   # a complete report of an earlier run
    else:
        out.write_text("not a folder\n", encoding="utf-8")   # --out is a file
    run = FakeRun(0, [1, 3, 4, 6])
    with pytest.raises(SystemExit) as rejected:
        _main(root, out, run)
    assert (rejected.value.code, run.calls) == (2, [])
    if leftover:
        assert stale.exists() and sorted(p.name for p in out.iterdir()) == [stale.name]   # the tool removes nothing
    else:
        assert out.read_text(encoding="utf-8") == "not a folder\n"
    empty = tmp_path / "empty"
    empty.mkdir()
    assert _main(root, empty, FakeRun(0, ALL_LINES)) == 0


def test_des_vcs_087_failed_coverage_json_is_a_measurement_failure(root, tmp_path):
    out = tmp_path / "out"
    run = FakeRun(0, ALL_LINES, json_code=1)   # the report file is complete, but the command failed
    assert _outcome(root, out, run) == 4
    text = (out / "raport.md").read_text(encoding="utf-8")
    assert "- Awaria pomiaru: `coverage json` zakończył się kodem 1" in text
    assert "coverage-json.log" in text and "luk nie rozstrzygano" in text
    assert "## Moduły" not in text and "- Blokady:" not in text


def test_des_vcs_087_missing_json_report_is_a_measurement_failure(root, tmp_path):
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(0, ALL_LINES, json_written=False)) == 4
    text = (out / "raport.md").read_text(encoding="utf-8")
    assert "- Awaria pomiaru: `coverage json` nie zapisał pliku coverage.json" in text
    assert "coverage-json.log" in text and "## Moduły" not in text


def test_des_vcs_087_pytest_command_and_environment(root, tmp_path):
    run = FakeRun(0, ALL_LINES)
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
    text = coverage_review.render(coverage_review.report_lines(GapReport(findings), coverage), version="abc123",
                                  scope="pełna suita", seconds=12.5)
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


@pytest.mark.parametrize("json_text, problem", [
    ("{\"files\": ", "nie jest poprawnym JSON"),
    ("{}", "brak klucza 'files'"),
    (json.dumps({"files": {"src/vcs_lite/m.py": {"executed_lines": [1], "missing_lines": []}}}), "brak klucza 'summary'"),
    ("[]", "nieoczekiwana struktura"),
    ('{"files": []}', "nieoczekiwana struktura"),
])
def test_des_vcs_087_unreadable_json_report_is_a_measurement_failure(root, tmp_path, json_text, problem):
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(0, ALL_LINES, json_text=json_text)) == 4
    text = (out / "raport.md").read_text(encoding="utf-8")
    assert "- Awaria pomiaru: nieczytelny coverage.json: " in text and problem in text
    assert "coverage-json.log" in text and "## Moduły" not in text


# DES-VCS-088 (DEC-VCS-142): the result is pinned to the index tree, the tools and the pytest summary.

VARIANTS = {   # exit code: the fake run and the number of passed tests its pytest summary gives
    0: (dict(pytest_code=0, executed=ALL_LINES, pytest_log="....\n5 passed in 1.23s\n"), 5),
    1: (dict(pytest_code=1, executed=ALL_LINES, pytest_log="F...\n1 failed, 4 passed in 1.23s\n"), 4),
    3: (dict(pytest_code=0, executed=[1, 3, 4, 6], pytest_log="....\n5 passed, 1 warning in 1.23s\n"), 5),
    4: (dict(pytest_code=0, executed=ALL_LINES, json_code=1, pytest_log="....\n5 passed in 1.23s (0:00:01)\n"), 5),
}


def _exit_code(call) -> int | str:
    """The exit code of a call that may end with SystemExit (argparse), or the exception it let through."""
    try:
        return call()
    except SystemExit as stop:
        return stop.code
    except Exception as error:  # noqa: BLE001 - a crash is reported as a wrong outcome
        return repr(error)


@pytest.mark.parametrize("code", sorted(VARIANTS))
def test_des_vcs_088_report_pins_tree_tools_and_pytest_summary(root, tmp_path, code):
    fake, passed = VARIANTS[code]
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(**fake)) == code
    text = (out / "raport.md").read_text(encoding="utf-8")
    summary = fake["pytest_log"].splitlines()[-1]
    expected = [f"- Drzewo indeksu: {TREE}", f"- Python: {platform.python_version()}",
                f"- pytest: {metadata.version('pytest')}", f"- coverage: {metadata.version('coverage')}",
                f"- Podsumowanie pytest: {summary}",
                f"- Trailer: `Verified: coverage_review={code} tests={passed} tree={TREE}`"]
    assert [line for line in expected if line not in text.splitlines()] == []


@pytest.mark.parametrize("code", sorted(VARIANTS))
def test_des_vcs_088_trailer_for_every_exit_code(root, tmp_path, code):
    fake, passed = VARIANTS[code]
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(**fake)) == code
    trailer = out / "trailer.txt"
    assert trailer.is_file(), sorted(p.name for p in out.iterdir())
    assert trailer.read_text(encoding="utf-8") == f"Verified: coverage_review={code} tests={passed} tree={TREE}\n"


@pytest.mark.parametrize("pytest_log", [
    "",                                                                                   # nothing was written
    "....\nTraceback (most recent call last):\n  File \"x.py\", line 1\nKeyboardInterrupt\n",   # the run was cut off
])
def test_des_vcs_088_unreadable_pytest_summary_gives_question_mark(root, tmp_path, pytest_log):
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(0, ALL_LINES, pytest_log=pytest_log)) == 0   # the count does not decide the code
    trailer = out / "trailer.txt"
    assert trailer.is_file(), sorted(p.name for p in out.iterdir())
    assert trailer.read_text(encoding="utf-8") == f"Verified: coverage_review=0 tests=? tree={TREE}\n"
    lines = (out / "raport.md").read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if line.startswith("- Podsumowanie pytest: nie odczytano")] != [], lines


@pytest.mark.parametrize("log_text, summary, passed", [
    ("....\n859 passed in 92.29s\n", "859 passed in 92.29s", 859),
    ("859 passed, 2 warnings in 92.29s (0:01:32)\n", "859 passed, 2 warnings in 92.29s (0:01:32)", 859),
    ("===== 3 passed in 0.10s =====\n", "3 passed in 0.10s", 3),
    ("1 failed, 4 passed, 1 skipped in 1.00s\n", "1 failed, 4 passed, 1 skipped in 1.00s", 4),
    ("3 passed, 1 xpassed in 1.00s\n", "3 passed, 1 xpassed in 1.00s", 3),
    ("2 failed in 1s\n", "2 failed in 1s", 0),
    ("1 error in 0.50s\n", "1 error in 0.50s", 0),
    ("no tests ran in 0.01s\n", "no tests ran in 0.01s", 0),
    ("1 passed in 0.10s\n\n\n", "1 passed in 0.10s", 1),
    ("5 passed in 1.00s\nTraceback (most recent call last):\n", None, None),
    ("passed in 1.00s\n", None, None),
    ("", None, None),
])
def test_des_vcs_088_pytest_summary_line(log_text, summary, passed):
    assert coverage_review.pytest_summary(log_text) == (summary, passed)


@pytest.mark.parametrize("tree", ["", "abc", "a" * 39, "a" * 41, "a" * 63, "A" * 40, "g" * 40, " " + "a" * 40])
def test_des_vcs_088_tree_must_be_an_object_name(root, tmp_path, tree):
    out, run = tmp_path / "out", FakeRun(0, ALL_LINES)
    assert (_exit_code(lambda: _main(root, out, run, tree=tree)), run.calls, out.exists()) == (2, [], False)
    for valid in ("a" * 40, "b" * 64):
        assert _exit_code(lambda: _main(root, tmp_path / valid[:4], FakeRun(0, ALL_LINES), tree=valid)) == 0


def test_des_vcs_088_missing_tool_version_is_reported_not_raised(root, tmp_path, monkeypatch):
    def version(name):
        if name == "coverage":
            raise metadata.PackageNotFoundError(name)
        return metadata.version(name)
    monkeypatch.setattr(coverage_review, "metadata",
                        SimpleNamespace(version=version, PackageNotFoundError=metadata.PackageNotFoundError))
    out = tmp_path / "out"
    assert _outcome(root, out, FakeRun(0, ALL_LINES)) == 0
    lines = (out / "raport.md").read_text(encoding="utf-8").splitlines()
    assert "- coverage: brak" in lines and f"- pytest: {metadata.version('pytest')}" in lines


# ---------- DES-VCS-088: the copy is checked against the index (DEC-VCS-156), on real repositories ----------

PKG = "packages/vcs_lite"
PACKAGE_FILES = {f"{PKG}/src/vcs_lite/__init__.py": "", f"{PKG}/src/vcs_lite/m.py": MODULE_TEXT,
                 f"{PKG}/tests/test_m.py": "from vcs_lite import m\n\ndef test_req_vcs_001_x():\n    assert m.used()\n",
                 f"{PKG}/docs/POKRYCIE.md": "# R\n\n" + HEADER, f"{PKG}/pyproject.toml": "", f"{PKG}/tools/t.py": "x = 1\n",
                 "README.md": "poza pakietem\n"}


@pytest.fixture
def exported(repo, tmp_path, monkeypatch):
    """A repository with the package staged, the index tree, and a copy exported from that index."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for rel, text in PACKAGE_FILES.items():
        repo.write(rel, text)
    repo.git("add", "-A")
    tree = repo.git("write-tree").decode().strip()
    copy = tmp_path / "kopia"
    repo.git("checkout-index", "--all", f"--prefix={copy}/")
    return SimpleNamespace(repo=repo, tree=tree, copy=copy, root=copy / PKG)


def _review(exported, out: Path, run: FakeRun, **changes) -> int | str:
    args = {"--root": exported.root, "--out": out, "--version": "v", "--tree": exported.tree, "--repo": exported.repo.path,
            **changes}
    return _exit_code(lambda: coverage_review.main([str(x) for pair in args.items() for x in pair], run=run,
                                                   clock=iter([10.0, 22.5]).__next__))


def test_des_vcs_088_copy_equal_to_the_index_is_reviewed(exported, tmp_path):
    out, run = tmp_path / "out", FakeRun(0, ALL_LINES)
    assert _review(exported, out, run) == 0
    assert (out / "trailer.txt").read_text(encoding="utf-8") == f"Verified: coverage_review=0 tests=5 tree={exported.tree}\n"
    assert exported.repo.git("write-tree").decode().strip() == exported.tree   # the check left the index as it was


def _index_changed(exported) -> str:
    exported.repo.write(f"{PKG}/src/vcs_lite/m.py", MODULE_TEXT + "\nlater = 1\n")
    exported.repo.git("add", "-A")                       # another session staged something after the export
    return f"indeks zmienił się po eksporcie: git write-tree daje {exported.repo.git('write-tree').decode().strip()}"


def _file_edited_in_copy(exported) -> str:
    (exported.root / "src" / "vcs_lite" / "m.py").write_text(MODULE_TEXT + "x = 1\n", encoding="utf-8")
    return f"{PKG}/src/vcs_lite/m.py: treść w kopii różni się od drzewa"


def _file_missing_in_copy(exported) -> str:
    (exported.root / "tools" / "t.py").unlink()
    return f"{PKG}/tools/t.py: brak pliku w kopii"


def _extra_file_in_copy(exported) -> str:
    (exported.root / "tests" / "test_extra.py").write_text("def test_x():\n    assert True\n", encoding="utf-8")
    return f"{PKG}/tests/test_extra.py: plik w kopii spoza drzewa"


@pytest.mark.parametrize("case", [_index_changed, _file_edited_in_copy, _file_missing_in_copy, _extra_file_in_copy],
                         ids=lambda case: case.__name__.strip("_"))
def test_des_vcs_088_copy_differing_from_the_index_stops_with_5_and_no_trailer(exported, tmp_path, case):
    difference = case(exported)
    out, run = tmp_path / "out", FakeRun(0, ALL_LINES)
    assert (_review(exported, out, run), run.calls) == (5, [])            # the suite never starts
    assert sorted(p.name for p in out.iterdir()) == ["raport.md"]          # no trailer to paste
    lines = (out / "raport.md").read_text(encoding="utf-8").splitlines()
    assert f"- Drzewo indeksu: {exported.tree}" in lines
    assert "- Kopia niezgodna z indeksem: suita nie wystartowała, trailer nie powstał." in lines
    assert f"- {difference}" in lines


def test_des_vcs_088_files_outside_the_package_do_not_count(exported, tmp_path):
    (exported.copy / "README.md").write_text("zmienione poza pakietem\n", encoding="utf-8")
    assert _review(exported, tmp_path / "out", FakeRun(0, ALL_LINES)) == 0


def test_des_vcs_088_bytecode_written_by_the_tool_itself_does_not_count(exported, tmp_path):
    """Importing tests/verification of the copy leaves __pycache__ there before the check runs."""
    cache = exported.root / "tests" / "verification" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "corpus.cpython-312.pyc").write_bytes(b"\0")
    assert _review(exported, tmp_path / "out", FakeRun(0, ALL_LINES)) == 0


def test_des_vcs_088_a_folder_that_is_no_repository_stops_with_5(exported, tmp_path):
    out, run = tmp_path / "out", FakeRun(0, ALL_LINES)
    assert (_review(exported, out, run, **{"--repo": tmp_path / "nie-repo"}), run.calls) == (5, [])
    assert "git write-tree" in (out / "raport.md").read_text(encoding="utf-8")


def test_des_vcs_088_report_lists_at_most_20_differences(exported, tmp_path):
    for n in range(23):
        (exported.root / "tests" / f"test_extra_{n:02}.py").write_text("x = 1\n", encoding="utf-8")
    out = tmp_path / "out"
    assert _review(exported, out, FakeRun(0, ALL_LINES)) == 5
    lines = (out / "raport.md").read_text(encoding="utf-8").splitlines()
    assert sum("plik w kopii spoza drzewa" in line for line in lines) == 20
    assert "- … i 3 kolejnych różnic" in lines


def test_des_vcs_088_root_must_end_with_the_package_path(exported, tmp_path):
    out, run = tmp_path / "out", FakeRun(0, ALL_LINES)
    assert (_review(exported, out, run, **{"--package": "inny/pakiet"}), run.calls, out.exists()) == (2, [], False)
