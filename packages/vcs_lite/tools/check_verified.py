"""After-the-fact check of the `Verified:` commit trailers (DEC-VCS-142, DES-VCS-088), git read only.

Usage:
    python tools/check_verified.py --range <A..B> [--repo <repozytorium>] [--package <ścieżka pakietu>]
Checks every commit of the range that changes <package>/src/, <package>/tests/ or <package>/tools/ (DEC-VCS-156; paths
from the repository root;
default package packages/vcs_lite); other commits are skipped. Each checked commit needs exactly one trailer
`Verified: coverage_review=<code> tests=<n or ?> tree=<tree>` with coverage_review=0 and the tree of the commit.
Prints one line per violation, `<short sha>: DES-VCS-088: <description>`, and a count line on stderr.
Exit codes: 0 no violations, 1 violations, 2 invalid arguments or a git failure.
Runs only `git rev-parse`, `git rev-list` and `git log`, with GIT_OPTIONAL_LOCKS=0.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import NamedTuple

RULE = "DES-VCS-088"
DEFAULT_PACKAGE = "packages/vcs_lite"
CHECKED_FOLDERS = ("src", "tests", "tools")
VALUE = re.compile(r"coverage_review=(?P<code>-?\d+) tests=(?:\d+|\?) tree=(?P<tree>[0-9a-f]{40}|[0-9a-f]{64})")
FORMAT = "format:%h%x1f%T%x1f%(trailers:key=Verified,valueonly,unfold,separator=%x1e)"


class Commit(NamedTuple):
    short: str
    tree: str
    verified: tuple[str, ...]   # values of the Verified trailers, in message order


def violations(commit: Commit) -> list[str]:
    """What is wrong with the Verified trailer of one commit that changes src/, tests/ or tools/; [] when nothing."""
    return [f"{commit.short}: {RULE}: {description}" for description in descriptions(commit)]


def descriptions(commit: Commit) -> list[str]:
    if not commit.verified:
        return ["brak trailera Verified"]
    if len(commit.verified) > 1:
        return [f"liczba trailerów Verified: {len(commit.verified)}, oczekiwano jednego"]
    value = VALUE.fullmatch(commit.verified[0])
    if value is None:
        return [f"nieczytelny trailer Verified: {commit.verified[0]}"]
    found = []
    if value["code"] != "0":
        found.append(f"coverage_review={value['code']}, oczekiwano 0")
    if value["tree"] != commit.tree:
        found.append(f"tree={value['tree']} różne od drzewa commita {commit.tree}")
    return found


def parse_log(output: str) -> list[Commit]:
    """Commits from `git log -z --format=FORMAT`: short sha, tree and the Verified values, NUL between commits."""
    commits = []
    for record in filter(None, output.split("\0")):
        short, tree, values = record.split("\x1f")
        commits.append(Commit(short, tree, tuple(v for v in values.split("\x1e") if v)))
    return commits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sprawdzenie trailerów Verified (DES-VCS-088).")
    parser.add_argument("--range", dest="revisions", required=True, help="zakres commitów w postaci A..B")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="repozytorium; domyślnie bieżący katalog")
    parser.add_argument("--package", default=DEFAULT_PACKAGE,
                        help=f"ścieżka pakietu względem korzenia repozytorium; domyślnie {DEFAULT_PACKAGE}")
    args = parser.parse_args(argv)
    left, dots, right = args.revisions.partition("..")
    if not (dots and left and right) or right.startswith("."):
        parser.error(f"--range {args.revisions!r} nie ma postaci A..B")
    if git(args.repo, "rev-parse", "--git-dir").returncode != 0:
        parser.error(f"--repo {args.repo} nie jest repozytorium gita")
    for revision in (left, right):
        if git(args.repo, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{revision}^{{commit}}").returncode != 0:
            parser.error(f"--range: nieznana wersja {revision!r}")
    package = PurePosixPath(args.package)
    pathspecs = [f":(top){package / folder}/" for folder in CHECKED_FOLDERS]
    log = git(args.repo, "log", "--reverse", "-z", f"--format={FORMAT}", args.revisions, "--", *pathspecs)
    total = git(args.repo, "rev-list", "--count", args.revisions, "--")
    if log.returncode != 0 or total.returncode != 0:
        print(f"git: {(log.stderr or total.stderr).strip()}", file=sys.stderr)
        return 2
    commits = parse_log(log.stdout)
    found = [line for commit in commits for line in violations(commit)]
    for line in found:
        print(line)
    print(f"commity sprawdzone: {len(commits)}, pominięte (bez zmian w {package}/src/, {package}/tests/ i {package}/tools/): "
          f"{int(total.stdout) - len(commits)}, naruszenia: {len(found)}", file=sys.stderr)
    return 1 if found else 0


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Read-only git in the repository; optional locks off so that nothing, not even the index, is refreshed."""
    return subprocess.run(["git", "-C", str(repo), "-c", "log.showSignature=false", *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", check=False,
                          env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})


if __name__ == "__main__":
    sys.exit(main())
