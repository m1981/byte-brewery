"""Coverage review of vcs-lite (REQ-VCS-210): the full suite under coverage, gap analysis, report and exit code.

Usage, with the tool of the copy that is checked:
    python <kopia>/packages/vcs_lite/tools/coverage_review.py --root <kopia>/packages/vcs_lite --out <folder poza kopią> \
        --version <tekst> --tree <skrót z git write-tree przed eksportem kopii>
--out must not exist or be an empty folder; the tool removes nothing in it, so no result of an earlier run is read.
Writes pytest.log, .coverage, coverage-json.log, coverage.json, raport.md and trailer.txt into --out. Measures only the
pytest process (DEC-VCS-140). Fail-closed (DEC-VCS-143): a failed `coverage json`, a missing coverage.json or one that
cannot be read is a measurement failure, never a pass. Pinned to the version (DEC-VCS-142): the report names the index
tree, the Python, pytest and coverage versions and the pytest summary; trailer.txt holds the commit trailer
`Verified: coverage_review=<code> tests=<passed or ?> tree=<tree>` for every exit code but 2.
Exit codes: 0 suite passed without blockers, 1 suite failed, 2 invalid arguments, 3 suite passed with blockers,
4 measurement failure (gaps not decided). Design: DES-VCS-087, DES-VCS-088.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))   # the verification package of this copy

from verification.coverage_data import FileCoverage, read_json_report  # noqa: E402
from verification.coverage_gaps import GapReport, Result, analyse, parse_register  # noqa: E402

Runner = Callable[[list[str], Path, Mapping[str, str], Path], int]

PYTEST_ARGS = ["-p", "no:cacheprovider", "-q", "tests"]
RCFILE = "--rcfile=pyproject.toml"
REGISTER = Path("docs") / "POKRYCIE.md"
SCOPE = "pełna suita pytest; pokrycie gałęzi tylko w procesie pytest, bez procesów potomnych (DEC-VCS-140)"
SECTIONS = ((Result.REGISTER_ERROR, "Błędy rejestru (blokują)"), (Result.UNRESOLVED, "Luki bez rozstrzygnięcia (blokują)"),
            (Result.DEAD_CANDIDATE, "Kandydaci na kod martwy (blokują)"), (Result.REGISTERED, "Luki zarejestrowane"),
            (Result.STALE, "Wpisy nieaktualne"))
TREE_NAME = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")   # SHA-1 or SHA-256 object name, as `git write-tree` prints it
SUMMARY_LINE = re.compile(r"(?:no tests ran|\d+ [a-z]+(?:, \d+ [a-z]+)*) in \d+(?:\.\d+)?s(?: \(\d+:\d{2}:\d{2}\))?")
PASSED = re.compile(r"(?<![\w-])(\d+) passed\b")


def main(argv: list[str] | None = None, run: Runner | None = None, clock: Callable[[], float] = time.monotonic) -> int:
    root, out, version, tree = parse_args(argv)
    run = run or run_logged
    out.mkdir(parents=True, exist_ok=True)   # new or empty, checked in parse_args
    env = {**os.environ, "PYTHONPATH": "src"}
    pytest_cmd, json_cmd = commands(out)
    started = clock()
    code, body = review(root, out, run, env, pytest_cmd, json_cmd)
    summary, passed = pytest_summary((out / "pytest.log").read_text(encoding="utf-8", errors="replace")
                                     if (out / "pytest.log").is_file() else "")
    trailer = verified_trailer(code, passed, tree)
    text = render(body, version=version, scope=SCOPE, seconds=clock() - started, pins=pin_lines(tree, summary, trailer))
    (out / "raport.md").write_text(text, encoding="utf-8")
    (out / "trailer.txt").write_text(trailer + "\n", encoding="utf-8")
    return code


def review(root: Path, out: Path, run: Runner, env: Mapping[str, str], pytest_cmd: list[str],
           json_cmd: list[str]) -> tuple[int, list[str]]:
    """The exit code and the report lines after the header: suite, measurement (fail-closed), gap analysis."""
    if run(pytest_cmd, root, env, out / "pytest.log") != 0:
        return 1, failed_lines()
    coverage, failure = read_measurement(run(json_cmd, root, env, out / "coverage-json.log"), out / "coverage.json")
    if failure is not None:
        return 4, measurement_failed_lines(failure)
    report = analyse({module: set(c.executed) for module, c in coverage.items()}, product_sources(root),
                     python_texts(root), parse_register((root / REGISTER).read_text(encoding="utf-8")))
    return (3 if report.blocking else 0), report_lines(report, coverage)


def parse_args(argv: list[str] | None) -> tuple[Path, Path, str, str]:
    parser = argparse.ArgumentParser(description="Przegląd pokrycia vcs-lite (REQ-VCS-210).")
    parser.add_argument("--root", type=Path, required=True, help="packages/vcs_lite sprawdzanej kopii")
    parser.add_argument("--out", type=Path, required=True, help="katalog wyników poza --root")
    parser.add_argument("--version", required=True, help="opis wersji do raportu")
    parser.add_argument("--tree", required=True, help="skrót drzewa indeksu z git write-tree przed eksportem kopii")
    args = parser.parse_args(argv)
    root, out = args.root.resolve(), args.out.resolve()
    if out.is_relative_to(root):
        parser.error("--out musi leżeć poza --root, żeby wyniki nie trafiły do sprawdzanej kopii")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("--out musi nie istnieć albo być pustym katalogiem, żeby nie odczytać wyników poprzedniego przebiegu")
    if not TREE_NAME.fullmatch(args.tree):
        parser.error(f"--tree {args.tree!r} nie jest skrótem drzewa (40 albo 64 znaki 0-9a-f z git write-tree)")
    return root, out, args.version, args.tree


def commands(out: Path) -> tuple[list[str], list[str]]:
    data = f"--data-file={out / '.coverage'}"
    coverage = [sys.executable, "-m", "coverage"]
    return ([*coverage, "run", RCFILE, data, "-m", "pytest", *PYTEST_ARGS],
            [*coverage, "json", RCFILE, data, "-o", str(out / "coverage.json")])


def read_measurement(json_code: int, path: Path) -> tuple[dict[str, FileCoverage], str | None]:
    """The data of `coverage json`, or why there is none to trust (fail-closed, DEC-VCS-143)."""
    if json_code != 0:
        return {}, f"`coverage json` zakończył się kodem {json_code}"
    if not path.is_file():
        return {}, "`coverage json` nie zapisał pliku coverage.json"
    try:
        return read_json_report(path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as error:
        return {}, f"nieczytelny coverage.json: nie jest poprawnym JSON ({error})"
    except KeyError as error:
        return {}, f"nieczytelny coverage.json: brak klucza {error}"
    except (TypeError, AttributeError) as error:
        return {}, f"nieczytelny coverage.json: nieoczekiwana struktura ({error})"


def pytest_summary(log_text: str) -> tuple[str | None, int | None]:
    """The pytest summary (last non-empty line of the log, without the `=` frame) and the number of passed tests.

    (None, None) when the last line is not a summary, e.g. an empty log or a run cut off by a traceback.
    """
    lines = [line.strip().strip("=").strip() for line in log_text.splitlines() if line.strip()]
    if not lines or not SUMMARY_LINE.fullmatch(lines[-1]):
        return None, None
    passed = PASSED.search(lines[-1])
    return lines[-1], int(passed.group(1)) if passed else 0


def verified_trailer(code: int, passed: int | None, tree: str) -> str:
    return f"Verified: coverage_review={code} tests={'?' if passed is None else passed} tree={tree}"


def package_version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "brak"


def pin_lines(tree: str, summary: str | None, trailer: str) -> list[str]:
    """What pins the result to a version (DEC-VCS-142): index tree, tools, pytest summary and the commit trailer."""
    return [f"- Drzewo indeksu: {tree}", f"- Python: {platform.python_version()}", f"- pytest: {package_version('pytest')}",
            f"- coverage: {package_version('coverage')}",
            f"- Podsumowanie pytest: {summary}" if summary is not None
            else "- Podsumowanie pytest: nie odczytano (ostatnia linia pytest.log nie jest podsumowaniem pytest; tests=?)",
            f"- Trailer: `{trailer}`"]


def run_logged(cmd: list[str], cwd: Path, env: Mapping[str, str], log: Path) -> int:
    """The real runner: the full output goes to the log file, never cut."""
    with log.open("w", encoding="utf-8") as stream:
        return subprocess.run(cmd, cwd=cwd, env=dict(env), stdout=stream, stderr=subprocess.STDOUT, check=False).returncode


def product_sources(root: Path) -> dict[str, str]:
    src = root / "src"
    return {p.relative_to(src).as_posix(): p.read_text(encoding="utf-8") for p in sorted((src / "vcs_lite").rglob("*.py"))}


def python_texts(root: Path) -> list[str]:
    """Where a name may be used: product, tests and tools."""
    return [p.read_text(encoding="utf-8") for folder in ("src", "tests", "tools") for p in sorted((root / folder).rglob("*.py"))]


def render(body: list[str], *, version: str, scope: str, seconds: float, pins: list[str] | tuple[str, ...] = ()) -> str:
    """raport.md: the header with the version and what pins it (DES-VCS-088), then the body of the variant."""
    lines = ["# Raport pokrycia — REQ-VCS-210", "", f"- Wersja: {version}", *pins, f"- Zakres: {scope}",
             f"- Czas przebiegu: {seconds:.1f} s", *body]
    return "\n".join(lines) + "\n"


def report_lines(report: GapReport, coverage: Mapping[str, FileCoverage]) -> list[str]:
    lines = [f"- Blokady: {sum(f.result.blocks for f in report.findings)}", ""]
    for result, title in SECTIONS:
        lines += [f"## {title}", "", *([f"- {f.message}" for f in report.of(result)] or ["- brak"]), ""]
    lines += ["## Moduły", "", "| Moduł | Instrukcje | Niewykonane linie | Gałęzie częściowe |", "|---|---|---|---|"]
    lines += [f"| {m} | {c.statements} | {len(c.missing)} | {c.partial_branches} |" for m, c in sorted(coverage.items())]
    return lines


def failed_lines() -> list[str]:
    return ["- Suita niezaliczona: luk nie rozstrzygano; pełny log w pytest.log."]


def measurement_failed_lines(failure: str) -> list[str]:
    return [f"- Awaria pomiaru: {failure}.",
            "- Suita zaliczona, ale pomiar nie dał danych: luk nie rozstrzygano; pełny log w coverage-json.log."]


if __name__ == "__main__":
    sys.exit(main())
