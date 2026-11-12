"""Generator of docs/TRACE.md (REQ-VCS-207, DEC-VCS-145): the only command that writes the file.

Usage, from packages/vcs_lite or with --root:
    python tools/write_trace.py [--root <packages/vcs_lite>]
Writes docs/TRACE.md only when it differs from the matrix generated from the current sources, so a second run changes
nothing. The text comes from verification.trace_file.expected_matrix, the same function the test compares with.
Exit codes: 0 written or already current, 2 invalid arguments. Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))   # the verification package of this copy

from verification.trace_file import TRACE, expected_matrix  # noqa: E402

REQUIRED = ("docs/SPEC.md", "docs/DESIGN.md", "docs/ACCEPTANCE.feature")


def main(argv: list[str] | None = None) -> int:
    root = parse_args(argv)
    target, text = root / TRACE, expected_matrix(root).encode("utf-8")
    if target.is_file() and target.read_bytes() == text:
        print(f"{TRACE}: bez zmian")
        return 0
    target.write_bytes(text)
    print(f"{TRACE}: zapisano")
    return 0


def parse_args(argv: list[str] | None) -> Path:
    parser = argparse.ArgumentParser(description="Generator docs/TRACE.md vcs-lite (REQ-VCS-207).")
    parser.add_argument("--root", type=Path, default=Path.cwd(),
                        help="katalog packages/vcs_lite; domyślnie bieżący katalog")
    root = parser.parse_args(argv).root.resolve()
    missing = [name for name in REQUIRED if not (root / name).is_file()]
    if missing:
        parser.error(f"--root {root} nie jest katalogiem pakietu vcs_lite: brak {', '.join(missing)}")
    return root


if __name__ == "__main__":
    sys.exit(main())
