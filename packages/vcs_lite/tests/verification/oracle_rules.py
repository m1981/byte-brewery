"""REQ-VCS-211: every test has an oracle — an assert, raises/warns/fail, or a helper that has one.

Helpers are matched by name, not by import (DES-VCS-084): two helpers sharing a name may let a test pass, which is
accepted, because the rule is there to catch tests that check nothing at all. Design: DES-VCS-084.
"""

from __future__ import annotations

import ast
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath

ORACLE_CALLS = frozenset({"raises", "warns", "fail"})   # pytest.raises / raises(...), pytest.warns, pytest.fail


@dataclass(frozen=True)
class Function:
    file: str
    name: str
    asserts: bool               # an oracle in its own body
    calls: frozenset[str]       # names it calls, as plain names or attributes


def tests_without_oracle(sources: Mapping[str, str]) -> list[str]:
    """Findings for test functions with no oracle, for file path (relative to tests/) -> source text."""
    functions = [f for path, text in sources.items() for f in functions_in(path, text)]
    with_oracle = names_with_oracle(functions)
    return sorted(f"{f.file}::{f.name}: REQ-VCS-211: test nie ma wyroczni"
                  for f in functions if is_test(f) and not has_oracle(f, with_oracle))


tests_without_oracle.__test__ = False   # named like a test; pytest must not collect it where it is imported


def functions_in(path: str, text: str) -> list[Function]:
    """Every def, also methods and nested ones; decorators and defaults are not part of the body."""
    found = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = [inner for statement in node.body for inner in ast.walk(statement)]
            calls = frozenset(filter(None, (_called_name(n) for n in body if isinstance(n, ast.Call))))
            asserts = any(isinstance(n, ast.Assert) for n in body) or bool(calls & ORACLE_CALLS)
            found.append(Function(path, node.name, asserts, calls))
    return found


def names_with_oracle(functions: Iterable[Function]) -> set[str]:
    """Fixed point: a name has an oracle when a function of that name asserts, or calls a name that has one."""
    functions = list(functions)
    found = {f.name for f in functions if f.asserts}
    while added := {f.name for f in functions if f.calls & found} - found:
        found |= added
    return found


def is_test(f: Function) -> bool:
    """What pytest collects: a test_… function in a test_*.py file; helpers elsewhere only lend their oracle."""
    return f.name.startswith("test_") and PurePosixPath(f.file).name.startswith("test_")


def has_oracle(f: Function, with_oracle: set[str]) -> bool:
    return f.asserts or bool(f.calls & with_oracle)


def _called_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None
