"""REQ-VCS-209: links, anchors and reachability of the documents, on the real docs/ and on small examples (DES-VCS-085)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import GIT_ENV
from verification.corpus import load_corpus
from verification.doc_links import DocReport, check, exceptions_from
from verification.doc_sources import check_docs, doc_files
from verification.trace_matrix import render_matrix

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
START = "PROMPT-STARTOWY.md"


def _check(docs: dict[str, str], *, binaries: tuple[str, ...] = (), exceptions: dict[str, str] | None = None,
           outside: tuple[str, ...] = ()) -> DocReport:
    """docs: path -> text of the linkable files; binaries: other files present in docs/; outside: paths beyond docs/."""
    return check(set(docs) | set(binaries), docs, START, exceptions or {}, outside_ok=lambda p: p in outside)


def _start(links: str) -> dict[str, str]:
    return {START: f"# Start\n\n{links}\n"}


# ---------- the real documents ----------

def test_req_vcs_209_docs_are_reachable_and_links_resolve():
    errors = check_docs(DOCS).errors
    assert not errors, "\n" + "\n".join(errors)


# ---------- broken links and anchors ----------

def test_req_vcs_209_checker_reports_missing_file():
    report = _check(_start("[a](A.md) i [b](B.md)") | {"A.md": "# A\n"})
    assert report.errors == [f"{START}: REQ-VCS-209: odsyłacz „B.md” wskazuje nieistniejący plik"]


def test_req_vcs_209_checker_reports_missing_anchor():
    report = _check(_start("[a](A.md#jest) [b](A.md#brak) [c](#start) [d](#nie-ma)") | {"A.md": "# A\n\n## Jest\n"})
    assert report.errors == [f"{START}: REQ-VCS-209: kotwica „#nie-ma” nie ma nagłówka",
                             f"{START}: REQ-VCS-209: kotwica „A.md#brak” nie ma nagłówka"]


@pytest.mark.parametrize("heading, anchor", [
    ("Kontrola weryfikacji — przyjęte 2026-11-11", "kontrola-weryfikacji--przyjęte-2026-11-11"),
    ("Kontrola weryfikacji (REQ-VCS-208–211)", "kontrola-weryfikacji-req-vcs-208211"),
    ("Żółw i źdźbło", "żółw-i-źdźbło"),
    ("7. Studium przypadku: przegląd", "7-studium-przypadku-przegląd"),
    ("Plan `testów` i *wyniki*", "plan-testów-i-wyniki"),
    ("snake_case zostaje", "snake_case-zostaje"),
])
def test_des_vcs_085_anchor_follows_github_rule(heading, anchor):
    assert _check(_start(f"[a](A.md#{anchor})") | {"A.md": f"# A\n\n## {heading}\n"}).errors == []


def test_des_vcs_085_repeated_heading_gets_a_number():
    a = "# A\n\n## Wynik\n\n## Wynik\n"
    assert _check(_start("[a](A.md#wynik) [b](A.md#wynik-1)") | {"A.md": a}).errors == []
    assert _check(_start("[c](A.md#wynik-2)") | {"A.md": a}).errors == [f"{START}: REQ-VCS-209: kotwica „A.md#wynik-2” nie ma nagłówka"]


def test_des_vcs_085_html_anchor_is_id_or_name():
    page = '<html><body><h1 id="gora">G</h1><a name="dol"></a></body></html>'
    assert _check(_start("[a](P.html#gora) [b](P.html#dol)") | {"P.html": page}).errors == []


def test_des_vcs_085_links_in_code_are_ignored():
    text = "```\n[a](BRAK.md)\n```\n\n~~~\n<img src=\"brak.png\">\n~~~\n\nKod `[b](BRAK2.md)` w linii.\n"
    assert _check(_start(text)).errors == []


@pytest.mark.parametrize("target", ["http://example.org/x", "https://example.org/x#y", "mailto:a@example.org", "data:image/png;base64,AA"])
def test_des_vcs_085_external_schemes_are_skipped(target):
    assert _check(_start(f"[a]({target}) <img src=\"{target}\">")).errors == []


def test_des_vcs_085_percent_encoded_target_is_decoded():
    report = _check(_start("[a](Dwa%20s%C5%82owa.md#zdj%C4%99cie)") | {"Dwa słowa.md": "# D\n\n## Zdjęcie\n"})
    assert report.errors == []


def test_des_vcs_085_target_outside_docs_must_exist_but_is_not_followed():
    report = _check(_start("[a](../src/jest.py) [b](../src/brak.py) [c](sub/../../tests/t.md)"), outside=("../src/jest.py", "../tests/t.md"))
    assert report.errors == [f"{START}: REQ-VCS-209: odsyłacz „../src/brak.py” wskazuje nieistniejący plik"]


def test_des_vcs_085_relative_links_resolve_from_the_linking_file():
    docs = _start("[k](ui/KATALOG.md)") | {"ui/KATALOG.md": "# K\n\n[o](obraz.png) [s](../" + START + "#start)\n"}
    assert _check(docs, binaries=("ui/obraz.png",)).errors == []


# ---------- reachability and exceptions ----------

def test_req_vcs_209_checker_reports_unreachable_file():
    report = _check(_start("[a](A.md)") | {"A.md": "# A\n", "B.md": "# B\n"}, binaries=("img/c.png",))
    assert report.errors == ["B.md: REQ-VCS-209: plik nieosiągalny od PROMPT-STARTOWY.md",
                             "img/c.png: REQ-VCS-209: plik nieosiągalny od PROMPT-STARTOWY.md"]


def test_des_vcs_085_non_text_files_are_leaves():
    docs = _start("[p](P.html)") | {"P.html": '<img src="obraz.png"><a href="dalej.md">x</a>', "dalej.md": "# D\n"}
    assert _check(docs, binaries=("obraz.png",)).errors == []


def test_req_vcs_209_exception_with_reason_accepts_unreachable_file():
    report = _check(_start("") | {"B.md": "# B\n"}, exceptions={"B.md": "Archiwum makiet sprzed P21."})
    assert report == DocReport([], [])


def test_req_vcs_209_exception_without_reason_is_an_error():
    report = _check(_start("") | {"B.md": "# B\n"}, exceptions={"B.md": " "})
    assert report.errors == ["B.md: REQ-VCS-209: wyjątek bez powodu"]


@pytest.mark.parametrize("path, warning", [
    ("A.md", "A.md: REQ-VCS-209: wyjątek zbędny, plik jest osiągalny"),
    ("BRAK.md", "BRAK.md: REQ-VCS-209: wyjątek dla nieistniejącego pliku"),
])
def test_des_vcs_085_needless_exception_is_a_warning(path, warning):
    report = _check(_start("[a](A.md)") | {"A.md": "# A\n"}, exceptions={path: "Powód."})
    assert report == DocReport([], [warning])


def test_des_vcs_085_exceptions_are_read_from_the_design_table():
    design = ("# D\n\n#### Wyjątki osiągalności dokumentów\n\n| Ścieżka | Powód |\n|---|---|\n"
              "| `ui-mockups/a.html` | Archiwum. |\n| b.md |  |\n\nTekst po tabeli.\n\n| x.md | Inna tabela. |\n")
    assert exceptions_from(design) == {"ui-mockups/a.html": "Archiwum.", "b.md": ""}


def test_des_vcs_085_warnings_appear_in_the_matrix(tmp_path):
    for d in ("docs", "src/vcs_lite", "tests"):
        (tmp_path / d).mkdir(parents=True)
    for name in ("SPEC.md", "DESIGN.md", "ACCEPTANCE.feature"):
        (tmp_path / "docs" / name).write_text("", encoding="utf-8")
    warnings = _check(_start("[a](A.md)") | {"A.md": "# A\n"}, exceptions={"A.md": "Powód."}).warnings
    matrix = render_matrix(load_corpus(tmp_path / "docs", tmp_path / "src" / "vcs_lite", tmp_path / "tests"), warnings)
    assert "## Ostrzeżenia\n\n- A.md: REQ-VCS-209: wyjątek zbędny, plik jest osiągalny\n" in matrix


# ---------- which files docs/ holds, and links beyond it ----------

def test_des_vcs_085_targets_beyond_the_repository_are_not_checked(tmp_path):
    """Inside the repository a target must exist; beyond it, like a URL, it is not part of the commit and is skipped."""
    docs = tmp_path / "repo" / "packages" / "vcs_lite" / "docs"
    docs.mkdir(parents=True)
    (tmp_path / "repo" / "README.md").write_text("# R\n", encoding="utf-8")
    (docs / "DESIGN.md").write_text("# D\n", encoding="utf-8")
    (docs / START).write_text("[d](DESIGN.md) [r](../../../README.md) [x](../../../BRAK.md) [o](../../../../inne/zrodlo.txt)\n",
                              encoding="utf-8")
    assert check_docs(docs).errors == [f"{START}: REQ-VCS-209: odsyłacz „../../../BRAK.md” wskazuje nieistniejący plik"]


def test_des_vcs_085_file_list_comes_from_index_or_directory(repo, tmp_path):
    repo.write("docs/A.md", "# A\n")
    repo.write("docs/ui/b.png", "png")
    repo.git("add", "docs")
    repo.write("docs/szkic.md", "# nieśledzony\n")
    assert doc_files(repo.path / "docs", env=GIT_ENV) == {"A.md", "ui/b.png"}
    plain = tmp_path / "kopia" / "docs"
    (plain / "ui").mkdir(parents=True)
    (plain / "A.md").write_text("# A\n", encoding="utf-8")
    (plain / "ui" / "b.png").write_text("png", encoding="utf-8")
    assert doc_files(plain, env=GIT_ENV) == {"A.md", "ui/b.png"}
