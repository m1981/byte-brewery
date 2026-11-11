"""REQ-VCS-210: gap analysis by T-VCS-02 on small examples, and the real register (DES-VCS-086)."""

from __future__ import annotations

from pathlib import Path

import pytest

from verification.coverage_gaps import analyse, functions_in, parse_register, register_problems

ROOT = Path(__file__).resolve().parents[1]
MODULE = 'vcs_lite/m.py'
TEXT = '''"""Doc."""

def used():
    return 1

def unused():
    return 2
'''
ALL_LINES, WITHOUT_UNUSED = {1, 3, 4, 6, 7}, {1, 3, 4, 6}   # defs run on import; line 7 only when unused() is called
HEADER = "| Symbol | Kategoria | Uzasadnienie | Dowód |\n|---|---|---|---|\n"


def _analyse(executed, text=TEXT, rows="", refs=()):
    return analyse({MODULE: executed}, {MODULE: text}, [text, *refs], parse_register(HEADER + rows))


# ---------- T-VCS-02, one test per row ----------

@pytest.mark.parametrize("rows, detail", [
    ("| `vcs_lite/m.py:unused` | INNA | Powód. | Krok 1 |\n", "nieznana kategoria „INNA”"),
    ("| `vcs_lite/m.py:unused` | ANALIZA |  | Krok 1 |\n", "puste uzasadnienie"),
    ("| `vcs_lite/m.py:unused` | ANALIZA | Powód. |  |\n", "pusty dowód"),
    ("| `vcs_lite/m.py unused` | ANALIZA | Powód. | Krok 1 |\n", "symbol bez „:”"),
    ("| `vcs_lite/m.py:unused` | ANALIZA | Powód. | Krok 1 |\n| `vcs_lite/m.py:unused` | ANALIZA | Inny. | Krok 2 |\n",
     "drugi wpis tego symbolu"),
])
def test_t_vcs_02_malformed_entry_is_a_register_error(rows, detail):
    report = _analyse(WITHOUT_UNUSED, rows=rows)
    symbol = rows.split("`")[1]
    assert f"{symbol}: REQ-VCS-210: błąd rejestru: {detail}" in report.messages()
    assert report.blocking


def test_t_vcs_02_malformed_entry_wins_over_missing_symbol():
    report = _analyse(ALL_LINES, rows="| `vcs_lite/m.py:gone` | INNA | Powód. | Krok 1 |\n")
    assert report.messages() == ["vcs_lite/m.py:gone: REQ-VCS-210: błąd rejestru: nieznana kategoria „INNA”"]


def test_t_vcs_02_entry_for_missing_symbol_is_stale():
    report = _analyse(ALL_LINES, rows="| `vcs_lite/m.py:gone` | ANALIZA | Powód. | Krok 1 |\n")
    assert report.messages() == ["vcs_lite/m.py:gone: REQ-VCS-210: wpis nieaktualny: brak takiej funkcji"]
    assert not report.blocking


@pytest.mark.parametrize("body", ['"""Only a docstring."""', "pass", "...", "raise NotImplementedError",
                                  'raise NotImplementedError("port")'])
def test_t_vcs_02_abstract_function_is_skipped(body):
    assert _analyse({1, 2}, text=f"class Port:\n    def open(self):\n        {body}\n").messages() == []


def test_t_vcs_02_entry_for_abstract_function_is_stale():
    report = _analyse({1, 2}, text="class Port:\n    def open(self):\n        pass\n",
                      rows="| `vcs_lite/m.py:Port.open` | DEZAKTYWOWANY | Port. | DES-VCS-036 |\n")
    assert report.messages() == ["vcs_lite/m.py:Port.open: REQ-VCS-210: wpis nieaktualny: funkcja abstrakcyjna"]


def test_des_vcs_086_body_with_one_more_statement_is_not_abstract():
    report = _analyse({1, 2}, text="class Port:\n    def open(self):\n        ...\n        return 1\n")
    assert report.messages() == ["vcs_lite/m.py:Port.open: REQ-VCS-210: kandydat na kod martwy"]


def test_t_vcs_02_executed_function_without_entry_is_fine():
    assert _analyse(ALL_LINES).messages() == []


def test_t_vcs_02_entry_for_executed_function_is_stale():
    report = _analyse(ALL_LINES, rows="| `vcs_lite/m.py:used` | ANALIZA | Powód. | Krok 1 |\n")
    assert report.messages() == ["vcs_lite/m.py:used: REQ-VCS-210: wpis nieaktualny: funkcja wykonana"]


@pytest.mark.parametrize("category", ["ANALIZA", "DEZAKTYWOWANY"])
def test_t_vcs_02_registered_gap_does_not_block(category):
    report = _analyse(WITHOUT_UNUSED, rows=f"| `vcs_lite/m.py:unused` | {category} | Powód. | Krok 1 |\n")
    assert report.messages() == [f"vcs_lite/m.py:unused: REQ-VCS-210: luka zarejestrowana: {category}"]
    assert not report.blocking


def test_t_vcs_02_unreferenced_unexecuted_function_is_a_dead_code_candidate():
    report = _analyse(WITHOUT_UNUSED)
    assert report.messages() == ["vcs_lite/m.py:unused: REQ-VCS-210: kandydat na kod martwy"]
    assert report.blocking


def test_t_vcs_02_referenced_unexecuted_function_is_an_unresolved_gap():
    report = _analyse(WITHOUT_UNUSED, refs=("x = m.unused()\n",))
    assert report.messages() == ["vcs_lite/m.py:unused: REQ-VCS-210: luka bez rozstrzygnięcia"]
    assert report.blocking


# ---------- the function model (DES-VCS-086) ----------

def test_des_vcs_086_qualified_names():
    text = ("class A:\n    def m(self):\n        return 1\n\n    class B:\n        def m(self):\n            return 2\n\n"
            "def f():\n    def g():\n        return 3\n    return g\n")
    assert [s.symbol for s in functions_in(MODULE, text)] == [
        "vcs_lite/m.py:A.m", "vcs_lite/m.py:A.B.m", "vcs_lite/m.py:f", "vcs_lite/m.py:f.g"]


def test_des_vcs_086_nested_header_belongs_to_outer_function():
    text = "def outer():\n    def inner():\n        return 1\n    return 0\n"
    spans = {s.symbol: s.statement_lines for s in functions_in(MODULE, text)}
    assert spans == {"vcs_lite/m.py:outer": {2, 4}, "vcs_lite/m.py:outer.inner": {3}}
    assert _analyse({1, 2, 4}, text=text).messages() == ["vcs_lite/m.py:outer.inner: REQ-VCS-210: kandydat na kod martwy"]


def test_des_vcs_086_docstring_is_not_a_statement():
    report = _analyse({1, 2}, text='def f():\n    """Doc."""\n    return 1\n')
    assert report.messages() == ["vcs_lite/m.py:f: REQ-VCS-210: kandydat na kod martwy"]


def test_des_vcs_086_references_are_whole_words_outside_own_definition():
    text = "class W:\n    def show(self):\n        return 1\n"
    assert _analyse({1, 2}, text=text, refs=("self._show()\nx.shows = 1\n",)).messages() == [
        "vcs_lite/m.py:W.show: REQ-VCS-210: kandydat na kod martwy"]
    assert _analyse({1, 2}, text=text, refs=("w.show()\n",)).messages() == [
        "vcs_lite/m.py:W.show: REQ-VCS-210: luka bez rozstrzygnięcia"]


def test_des_vcs_086_pragma_no_cover_does_not_hide_a_function():
    report = _analyse({1}, text="def f():  # pragma: no cover\n    return 1\n")
    assert report.messages() == ["vcs_lite/m.py:f: REQ-VCS-210: kandydat na kod martwy"]


def test_des_vcs_086_register_symbol_format():
    entries = parse_register(HEADER + "| `vcs_lite/ui/main.py:main` | ANALIZA | P. | D. |\n"
                                      "| vcs_lite/m.py:A.m | ANALIZA | P. | D. |\n"
                                      "| `vcs_lite/m.py` | ANALIZA | P. | D. |\n")
    assert [e.symbol for e in entries] == ["vcs_lite/ui/main.py:main", "vcs_lite/m.py:A.m", "vcs_lite/m.py"]
    sources = {"vcs_lite/ui/main.py": "def main():\n    return 0\n", MODULE: "class A:\n    def m(self):\n        return 1\n"}
    assert [f"{f.symbol}: {f.result.value}: {f.detail}" for f in register_problems(sources, entries)] == [
        "vcs_lite/m.py: błąd rejestru: symbol bez „:”"]


def test_des_vcs_086_removed_function_leaves_no_result():
    assert _analyse({1, 3, 4}, text=TEXT.split("\ndef unused")[0] + "\n").messages() == []


# ---------- the real register ----------

def test_req_vcs_210_register_is_well_formed():
    src = ROOT / "src"
    sources = {p.relative_to(src).as_posix(): p.read_text(encoding="utf-8") for p in sorted(src.rglob("*.py"))}
    register = parse_register((ROOT / "docs" / "POKRYCIE.md").read_text(encoding="utf-8"))
    problems = [f"{f.symbol}: {f.result.value}: {f.detail}" for f in register_problems(sources, register)]
    assert not problems, "\n" + "\n".join(problems)
