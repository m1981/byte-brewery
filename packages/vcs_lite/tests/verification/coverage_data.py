"""Adapter of the coverage JSON report (`coverage json`): per module executed lines, missing lines, partial branches.

The only module that knows the report format; it parses text and does not import coverage. Modules are keyed like
the register, from the package folder: "vcs_lite/ui/main.py". Design: DES-VCS-087.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import PurePosixPath

PACKAGE = "vcs_lite"


@dataclass(frozen=True)
class FileCoverage:
    executed: frozenset[int]
    missing: frozenset[int]
    statements: int
    partial_branches: int


def read_json_report(text: str) -> dict[str, FileCoverage]:
    report = {}
    for path, data in json.loads(text)["files"].items():
        module = module_key(path)
        if module is not None:
            summary = data["summary"]
            report[module] = FileCoverage(frozenset(data["executed_lines"]), frozenset(data["missing_lines"]),
                                          summary["num_statements"], summary.get("num_partial_branches", 0))
    return report


def module_key(path: str) -> str | None:
    """"src/vcs_lite/ui/main.py" or an absolute path -> "vcs_lite/ui/main.py"; None outside the package."""
    parts = PurePosixPath(path.replace("\\", "/")).parts
    return "/".join(parts[parts.index(PACKAGE):]) if PACKAGE in parts else None
