"""Coverage review of vcs-lite (REQ-VCS-210): the full suite under coverage, gap analysis, report and exit code.

Usage, with the tool of the copy that is checked:
    python <kopia>/packages/vcs_lite/tools/coverage_review.py --root <kopia>/packages/vcs_lite --out <folder poza kopią> --version <tekst>
Writes pytest.log, .coverage, coverage.json and raport.md into --out. Measures only the pytest process (DEC-VCS-140).
Exit codes: 0 suite passed without blockers, 1 suite failed, 2 invalid arguments, 3 suite passed with blockers.
Design: DES-VCS-087.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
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


def main(argv: list[str] | None = None, run: Runner | None = None, clock: Callable[[], float] = time.monotonic) -> int:
    root, out, version = parse_args(argv)
    run = run or run_logged
    out.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": "src"}
    pytest_cmd, json_cmd = commands(out)
    started = clock()
    if run(pytest_cmd, root, env, out / "pytest.log") != 0:
        (out / "raport.md").write_text(render_failed(version=version, seconds=clock() - started), encoding="utf-8")
        return 1
    run(json_cmd, root, env, out / "coverage-json.log")
    coverage = read_json_report((out / "coverage.json").read_text(encoding="utf-8"))
    report = analyse({module: set(c.executed) for module, c in coverage.items()}, product_sources(root),
                     python_texts(root), parse_register((root / REGISTER).read_text(encoding="utf-8")))
    text = render_report(report, coverage, version=version, scope=SCOPE, seconds=clock() - started)
    (out / "raport.md").write_text(text, encoding="utf-8")
    return 3 if report.blocking else 0


def parse_args(argv: list[str] | None) -> tuple[Path, Path, str]:
    parser = argparse.ArgumentParser(description="Przegląd pokrycia vcs-lite (REQ-VCS-210).")
    parser.add_argument("--root", type=Path, required=True, help="packages/vcs_lite sprawdzanej kopii")
    parser.add_argument("--out", type=Path, required=True, help="katalog wyników poza --root")
    parser.add_argument("--version", required=True, help="opis wersji do raportu")
    args = parser.parse_args(argv)
    root, out = args.root.resolve(), args.out.resolve()
    if out.is_relative_to(root):
        parser.error("--out musi leżeć poza --root, żeby wyniki nie trafiły do sprawdzanej kopii")
    return root, out, args.version


def commands(out: Path) -> tuple[list[str], list[str]]:
    data = f"--data-file={out / '.coverage'}"
    coverage = [sys.executable, "-m", "coverage"]
    return ([*coverage, "run", RCFILE, data, "-m", "pytest", *PYTEST_ARGS],
            [*coverage, "json", RCFILE, data, "-o", str(out / "coverage.json")])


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


def render_report(report: GapReport, coverage: Mapping[str, FileCoverage], *, version: str, scope: str, seconds: float) -> str:
    blockers = sum(f.result.blocks for f in report.findings)
    lines = ["# Raport pokrycia — REQ-VCS-210", "", f"- Wersja: {version}", f"- Zakres: {scope}",
             f"- Czas przebiegu: {seconds:.1f} s", f"- Blokady: {blockers}", ""]
    for result, title in SECTIONS:
        lines += [f"## {title}", "", *([f"- {f.message}" for f in report.of(result)] or ["- brak"]), ""]
    lines += ["## Moduły", "", "| Moduł | Instrukcje | Niewykonane linie | Gałęzie częściowe |", "|---|---|---|---|"]
    lines += [f"| {m} | {c.statements} | {len(c.missing)} | {c.partial_branches} |" for m, c in sorted(coverage.items())]
    return "\n".join(lines) + "\n"


def render_failed(*, version: str, seconds: float) -> str:
    return "\n".join(["# Raport pokrycia — REQ-VCS-210", "", f"- Wersja: {version}", f"- Zakres: {SCOPE}",
                      f"- Czas przebiegu: {seconds:.1f} s",
                      "- Suita niezaliczona: luk nie rozstrzygano; pełny log w pytest.log.", ""])


if __name__ == "__main__":
    sys.exit(main())
