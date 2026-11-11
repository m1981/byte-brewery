"""Reading the documents for REQ-VCS-209: which files docs/ holds and the text of the linkable ones.

A reading adapter like corpus: it lists the git index (`git ls-files`, read only) and reads files, never writes.
Design: DES-VCS-085.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping
from pathlib import Path

from verification.doc_links import LINKABLE_SUFFIXES, DocReport, check, exceptions_from

START = "PROMPT-STARTOWY.md"
EXCEPTIONS_DOC = "DESIGN.md"
REPO_ROOT_FROM_DOCS = "../../.."   # docs -> vcs_lite -> packages -> repository root


def doc_files(docs: Path, env: Mapping[str, str] | None = None) -> set[str]:
    """Files of docs/ in the git index; outside a repository (an exported index copy) every file of the folder."""
    listed = subprocess.run(["git", "-C", str(docs), "ls-files", "-z", "--", "."],
                            capture_output=True, env=dict(env) if env is not None else None, check=False)
    if listed.returncode == 0:
        return {p for p in listed.stdout.decode("utf-8").split("\0") if p and (docs / p).is_file()}
    return {p.relative_to(docs).as_posix() for p in docs.rglob("*") if p.is_file()}


def read_texts(docs: Path, files: set[str]) -> dict[str, str]:
    """Text of every file whose links are followed."""
    return {f: (docs / f).read_text(encoding="utf-8") for f in sorted(files) if f.endswith(LINKABLE_SUFFIXES)}


def check_docs(docs: Path) -> DocReport:
    """REQ-VCS-209 on a real docs/ folder: start prompt, exceptions table from DESIGN.md, targets beyond docs/ on disk."""
    files = doc_files(docs)
    exceptions = exceptions_from((docs / EXCEPTIONS_DOC).read_text(encoding="utf-8"))
    return check(files, read_texts(docs, files), START, exceptions, outside_ok=lambda p: outside_ok(docs, p))


def outside_ok(docs: Path, target: str) -> bool:
    """Inside the repository a target must exist; beyond it, like a URL, it is not part of the commit and is not checked.

    The same answer in the working copy and in an exported index copy, which holds only the repository.
    """
    path, root = (docs / target).resolve(), (docs / REPO_ROOT_FROM_DOCS).resolve()
    return not path.is_relative_to(root) or path.exists()
