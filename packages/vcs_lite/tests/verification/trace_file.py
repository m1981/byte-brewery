"""docs/TRACE.md against the current sources (REQ-VCS-207): the expected text and why the file differs from it.

One function computes the matrix for both the test, which only compares, and tools/write_trace.py, the only writer
(DEC-VCS-145). A reading adapter like corpus and doc_sources: it reads the package folder, never writes.
Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

from pathlib import Path

from verification.corpus import load_corpus
from verification.doc_sources import check_docs
from verification.trace_matrix import render_matrix
from verification.trace_rules import check_205

# DEC-VCS-037: before TDD a confirmed AT without a test is only a warning.
# Flip to True when TDD starts; from then on a missing test fails.
TDD_STARTED = True

TRACE = "docs/TRACE.md"
GENERATOR = "python tools/write_trace.py"


def expected_matrix(root: Path) -> str:
    """The text of docs/TRACE.md for the package folder root: the matrix with the warnings of REQ-VCS-205 before TDD
    and of the documents (DES-VCS-085)."""
    docs = root / "docs"
    corpus = load_corpus(docs, root / "src" / "vcs_lite", root / "tests")
    warnings = ([] if TDD_STARTED else check_205(corpus)) + check_docs(docs).warnings
    return render_matrix(corpus, warnings)


def trace_mismatch(root: Path) -> str | None:
    """Why docs/TRACE.md is not the generated matrix byte for byte, with the generator command; None when current."""
    path = root / TRACE
    if not path.is_file():
        problem = "brak pliku"
    elif path.read_bytes() != expected_matrix(root).encode("utf-8"):
        problem = "plik nieaktualny"
    else:
        return None
    return (f"{TRACE}: REQ-VCS-207: {problem}; wygeneruj w katalogu pakietu: {GENERATOR} "
            f"(albo z --root <packages/vcs_lite>) i sprawdź różnicę")
