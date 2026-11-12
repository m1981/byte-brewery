"""F1.3: mutation trial of the seeded-faults corpus. Each mutant makes one rule return an empty result.

For every mutant: back up the module, insert `return <empty>` as the first statement of the function, run
tests/test_seeded_faults.py, record which tests failed, restore the module in `finally` and compare it byte for byte
with the backup. A mutant is killed when the seeded test of its rule fails; any other failing test is listed too.
"""

from __future__ import annotations

import ast
import filecmp
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PKG = Path("/Users/michal/PycharmProjects/byte-brewery/packages/vcs_lite")
PY = "/Users/michal/PycharmProjects/byte-brewery/.venv/bin/python"
SCRATCH = Path(__file__).resolve().parent
BACKUP = SCRATCH / "f13-backup"
VER = PKG / "tests" / "verification"

TRACE = "test_ver_vcs_014_seeded_corpus_trips_each_traceability_rule"
VERIF = "test_ver_vcs_026_seeded_corpus_trips_each_verification_rule"
MUTANTS = [   # (module, function, empty result, test that must fail)
    *[("trace_rules.py", f"check_{n}", "[]", f"{TRACE}[REQ-VCS-{n}]") for n in (200, 201, 202, 203, 204, 205, 206)],
    ("trace_rules.py", "check_208", "[]", f"{VERIF}[REQ-VCS-208]"),
    ("doc_links.py", "check", "DocReport()", f"{VERIF}[REQ-VCS-209]"),
    ("coverage_gaps.py", "analyse", "GapReport()", f"{VERIF}[REQ-VCS-210]"),
    ("oracle_rules.py", "tests_without_oracle", "[]", f"{VERIF}[REQ-VCS-211]"),
]
FAILED_RE = re.compile(r"^FAILED tests/test_seeded_faults\.py::(\S+)", re.M)


def mutate(text: str, function: str, empty: str) -> str:
    node = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef) and n.name == function)
    first = node.body[0]
    lines = text.splitlines(keepends=True)
    lines.insert(first.lineno - 1, " " * first.col_offset + f"return {empty}  # MUTANT F1.3\n")
    return "".join(lines)


def run_tests() -> tuple[int, str]:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([PY, "-m", "pytest", "-p", "no:cacheprovider", "-q", "-rf", "tests/test_seeded_faults.py"],
                          cwd=PKG, env=env, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def main() -> int:
    BACKUP.mkdir(exist_ok=True)
    for name in {m[0] for m in MUTANTS}:
        shutil.copy2(VER / name, BACKUP / name)
    killed = survived = 0
    for module, function, empty, must_fail in MUTANTS:
        target = VER / module
        print(f"=== MUTANT {module}:{function} -> return {empty}", flush=True)
        try:
            target.write_text(mutate(target.read_text(encoding="utf-8"), function, empty), encoding="utf-8")
            code, output = run_tests()
        finally:
            shutil.copyfile(BACKUP / module, target)
        restored = filecmp.cmp(BACKUP / module, target, shallow=False)
        failed = FAILED_RE.findall(output)
        verdict = "ZABITY" if must_fail in failed else "PRZEŻYŁ"
        killed += verdict == "ZABITY"
        survived += verdict == "PRZEŻYŁ"
        others = [f for f in failed if f != must_fail]
        print(f"pytest exit={code}; oczekiwana porażka: {must_fail}; wynik: {verdict}", flush=True)
        print(f"inne porażki: {others or 'brak'}", flush=True)
        print(f"plik przywrócony (cmp z kopią): {'TAK' if restored else 'NIE'}", flush=True)
        print("--- pełny wynik pytest ---", flush=True)
        print(output, flush=True)
        if not restored:
            print("BŁĄD: plik nie został przywrócony", flush=True)
            return 2
    print(f"=== PODSUMOWANIE: zabite {killed}/{len(MUTANTS)}, przeżyły {survived}", flush=True)
    print("=== KONTROLA KOŃCOWA: wynik testów po przywróceniu wszystkich plików", flush=True)
    code, output = run_tests()
    print(f"pytest exit={code}\n{output}", flush=True)
    for name in sorted({m[0] for m in MUTANTS}):
        same = filecmp.cmp(BACKUP / name, VER / name, shallow=False)
        print(f"cmp {name}: {'identyczny' if same else 'RÓŻNY'}", flush=True)
    return 0 if survived == 0 and code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
