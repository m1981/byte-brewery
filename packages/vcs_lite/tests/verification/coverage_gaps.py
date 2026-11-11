"""REQ-VCS-210: functions never executed by the full suite, decided by the register docs/POKRYCIE.md (T-VCS-02).

Pure: source texts, executed lines and register rows in; findings out. A function is its `def` with a qualified name
and the lines of its own statements (no docstring, no bodies of nested definitions, whose headers belong to it).
Design: DES-VCS-086.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from enum import Enum

CATEGORIES = ("ANALIZA", "DEZAKTYWOWANY")   # the only lasting decisions; the rest is resolved in the increment
REGISTER_HEADER = "Symbol"


class Result(Enum):
    REGISTER_ERROR = "błąd rejestru"
    STALE = "wpis nieaktualny"
    REGISTERED = "luka zarejestrowana"
    DEAD_CANDIDATE = "kandydat na kod martwy"
    UNRESOLVED = "luka bez rozstrzygnięcia"

    @property
    def blocks(self) -> bool:
        return self in (Result.REGISTER_ERROR, Result.DEAD_CANDIDATE, Result.UNRESOLVED)


@dataclass(frozen=True)
class FunctionSpan:
    symbol: str                     # "vcs_lite/ui/main.py:Klasa.metoda"
    name: str
    def_line: int
    statement_lines: frozenset[int]
    abstract: bool                  # body of a port: only docstring, pass, ... or raise NotImplementedError


@dataclass(frozen=True)
class Entry:
    symbol: str
    category: str
    reason: str
    evidence: str


@dataclass(frozen=True)
class Finding:
    symbol: str
    result: Result
    detail: str = ""

    @property
    def message(self) -> str:
        return f"{self.symbol}: REQ-VCS-210: {self.result.value}" + (f": {self.detail}" if self.detail else "")


@dataclass(frozen=True)
class GapReport:
    findings: tuple[Finding, ...] = ()

    def messages(self) -> list[str]:
        return sorted(f.message for f in self.findings)

    def of(self, result: Result) -> list[Finding]:
        return sorted((f for f in self.findings if f.result is result), key=lambda f: f.message)

    @property
    def blocking(self) -> bool:
        return any(f.result.blocks for f in self.findings)


# ---------- the function model ----------

def functions_in(module: str, text: str) -> list[FunctionSpan]:
    """Every def of a module, also methods, nested functions and defs under if/try, in source order."""
    return sorted(_walk(module, ast.parse(text), ""), key=lambda s: s.def_line)


def _walk(module: str, node: ast.AST, prefix: str) -> Iterator[FunctionSpan]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield _span(module, prefix + child.name, child)
            yield from _walk(module, child, f"{prefix}{child.name}.")
        elif isinstance(child, ast.ClassDef):
            yield from _walk(module, child, f"{prefix}{child.name}.")
        else:
            yield from _walk(module, child, prefix)


def _span(module: str, qualname: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionSpan:
    body = node.body[1:] if _is_docstring(node.body[0]) else node.body
    lines = {statement.lineno for statement in body}
    lines |= {d.lineno for statement in body for d in getattr(statement, "decorator_list", [])}   # nested headers
    return FunctionSpan(f"{module}:{qualname}", node.name, node.lineno, frozenset(lines), all(map(_is_placeholder, body)))


def _is_docstring(statement: ast.stmt) -> bool:
    return isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str)


def _is_placeholder(statement: ast.stmt) -> bool:
    if isinstance(statement, ast.Pass):
        return True
    if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant):
        return statement.value.value is Ellipsis
    if isinstance(statement, ast.Raise) and statement.exc is not None:
        raised = statement.exc.func if isinstance(statement.exc, ast.Call) else statement.exc
        return isinstance(raised, ast.Name) and raised.id == "NotImplementedError"
    return False


def references(name: str, texts: Iterable[str]) -> int:
    """Whole-word uses of a name outside the lines that define a function of that name."""
    use = re.compile(rf"\b{re.escape(name)}\b")
    definition = re.compile(rf"^\s*(?:async\s+)?def\s+{re.escape(name)}\b")
    return sum(len(use.findall(line)) for text in texts for line in text.splitlines() if not definition.match(line))


# ---------- the register ----------

def parse_register(markdown: str) -> list[Entry]:
    """Rows of the first table whose header starts with „Symbol”; symbols lose their backticks."""
    entries, in_table = [], False
    lines = iter(markdown.splitlines())
    for line in lines:
        if not in_table:
            in_table = _cells(line)[:1] == [REGISTER_HEADER]
            if in_table:
                next(lines, None)   # separator
        elif line.startswith("|"):
            symbol, category, reason, evidence = (_cells(line) + [""] * 4)[:4]
            entries.append(Entry(symbol.strip("`"), category, reason, evidence))
        else:
            break
    return entries


def register_problems(sources: Mapping[str, str], register: list[Entry]) -> list[Finding]:
    """Malformed entries and entries of functions that do not exist; checkable without coverage data."""
    return _check_register(_spans(sources), register)[0]


def _check_register(spans: Mapping[str, FunctionSpan], register: list[Entry]) -> tuple[list[Finding], dict[str, Entry]]:
    """T-VCS-02 rows 1–2 first: a malformed entry is an error even when its function is gone."""
    findings, valid, seen = [], {}, set()
    for entry in register:
        error = _entry_error(entry, seen)
        seen.add(entry.symbol)
        if error:
            findings.append(Finding(entry.symbol, Result.REGISTER_ERROR, error))
        elif entry.symbol not in spans:
            findings.append(Finding(entry.symbol, Result.STALE, "brak takiej funkcji"))
        else:
            valid[entry.symbol] = entry
    return findings, valid


def _entry_error(entry: Entry, seen: set[str]) -> str | None:
    if ":" not in entry.symbol:
        return "symbol bez „:”"
    if entry.symbol in seen:
        return "drugi wpis tego symbolu"
    if entry.category not in CATEGORIES:
        return f"nieznana kategoria „{entry.category}”"
    if not entry.reason:
        return "puste uzasadnienie"
    if not entry.evidence:
        return "pusty dowód"
    return None


# ---------- the analysis ----------

def analyse(executed: Mapping[str, set[int]], sources: Mapping[str, str], texts: Iterable[str],
            register: list[Entry]) -> GapReport:
    """T-VCS-02 for every function of sources (module path -> text); executed: module path -> executed lines."""
    texts = list(texts)
    spans = _spans(sources)
    findings, valid = _check_register(spans, register)
    for span in spans.values():
        entry = valid.get(span.symbol)
        module = span.symbol.split(":", 1)[0]
        if span.abstract:
            result = Finding(span.symbol, Result.STALE, "funkcja abstrakcyjna") if entry else None
        elif span.statement_lines & executed.get(module, set()):
            result = Finding(span.symbol, Result.STALE, "funkcja wykonana") if entry else None
        elif entry:
            result = Finding(span.symbol, Result.REGISTERED, entry.category)
        elif references(span.name, texts):
            result = Finding(span.symbol, Result.UNRESOLVED)
        else:
            result = Finding(span.symbol, Result.DEAD_CANDIDATE)
        if result:
            findings.append(result)
    return GapReport(tuple(findings))


def _spans(sources: Mapping[str, str]) -> dict[str, FunctionSpan]:
    return {s.symbol: s for module, text in sources.items() for s in functions_in(module, text)}


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")] if line.startswith("|") else []
