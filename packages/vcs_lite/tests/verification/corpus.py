"""Reading the traceability corpus: ID definitions and references in the documents, scenarios, tests and modules.

Also the ID syntax shared by every check: full IDs, en dash ranges, test names. Design: DES-VCS-040, DES-VCS-082.
"""

from __future__ import annotations

import ast
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

PREFIXES = "NEED|REQ|DEC|UC|AT|VER|DES|Q|OBS|T|S"
ID_RE = re.compile(rf"\b(?:{PREFIXES})-VCS-\d+[a-z]?\b")
RANGE_RE = re.compile(rf"\b({PREFIXES})-VCS-(\d+)–(\d+)\b")
# A full ID (optionally a range) followed by bare numbers: "REQ-VCS-003, 004" or "Q-VCS-001–004 i 006".
SHORTHAND_RE = re.compile(rf"\b(?:{PREFIXES})-VCS-\d+[a-z]?(?:–\d+)?(?:,\s*\d{{2,3}}\b|\s+i\s+\d{{2,3}}\b)")
ROW_DEF_RE = re.compile(rf"^\| ((?:{PREFIXES})-VCS-\d+[a-z]?) \|", re.M)
HEADING_DEF_RE = re.compile(rf"^#{{2,4}} ((?:{PREFIXES})-VCS-\d+[a-z]?)\b", re.M)
TEST_NAME_RE = re.compile(r"^test_(at|req|des|ver|uc|t|s)_vcs_(\d+)_")
TRACE_LINE_RE = re.compile(r"^Trace:\s*(.+)$", re.M)
DEFINING_DOCS = ("SPEC.md", "DESIGN.md")
REFERENCE_ONLY_DOCS = ("MANUAL-UI.md", "ui-reference/UI-REFERENCE.md")   # cite IDs but define none
FEATURE = "ACCEPTANCE.feature"


@dataclass
class Definition:
    id: str
    source: str
    text: str


@dataclass
class Scenario:
    at: str
    tags: list[str]
    confirmed: bool


@dataclass
class Corpus:
    definitions: dict[str, list[Definition]] = field(default_factory=lambda: defaultdict(list))
    references: list[tuple[str, str]] = field(default_factory=list)  # (id, source)
    shorthands: list[tuple[str, str]] = field(default_factory=list)  # (text, source)
    scenarios: list[Scenario] = field(default_factory=list)
    tests: list[tuple[str, str]] = field(default_factory=list)  # (function name, file)
    modules: dict[str, list[str] | None] = field(default_factory=dict)  # module -> ids or None


# ---------- ID syntax ----------

def expand_refs(text: str) -> list[str]:
    """Return every ID mentioned in text, with en dash ranges expanded."""
    ids = ID_RE.findall(text)
    for prefix, start, end in RANGE_RE.findall(text):
        width = len(start)
        ids += [f"{prefix}-VCS-{n:0{width}d}" for n in range(int(start), int(end) + 1)]
    return list(dict.fromkeys(ids))


def test_id(name: str) -> str | None:
    """The ID a test names, e.g. test_req_vcs_005_x -> REQ-VCS-005; None without one."""
    m = TEST_NAME_RE.match(name)
    return f"{m.group(1).upper()}-VCS-{m.group(2)}" if m else None


test_id.__test__ = False   # a helper named like a test; pytest must not collect it


# ---------- reading ----------

def load_corpus(docs: Path, src: Path, tests: Path) -> Corpus:
    c = Corpus()
    for name in DEFINING_DOCS:
        text = (docs / name).read_text(encoding="utf-8")
        for id_, body in _sections(text):
            c.definitions[id_].append(Definition(id_, name, body))
        _read_citations(c, text, name)
    for name in REFERENCE_ONLY_DOCS:
        path = docs / name
        if path.exists():
            _read_citations(c, path.read_text(encoding="utf-8"), name)
    _read_feature(c, (docs / FEATURE).read_text(encoding="utf-8"))
    c.tests = _read_tests(tests)
    c.modules = _read_modules(src)
    return c


def _sections(text: str) -> list[tuple[str, str]]:
    """Split markdown into (defined id, body) for table rows and ID headings."""
    out = [(m.group(1), text[m.start(): text.find("\n", m.start())]) for m in ROW_DEF_RE.finditer(text)]
    heads = list(HEADING_DEF_RE.finditer(text))
    for m in heads:
        nxt = text.find("\n#", m.end())
        out.append((m.group(1), text[m.start(): nxt if nxt != -1 else len(text)]))
    return out


def _read_citations(c: Corpus, text: str, source: str) -> None:
    c.references += [(i, source) for i in expand_refs(text)]
    c.shorthands += [(m.group(0), source) for m in SHORTHAND_RE.finditer(text)]


def _read_feature(c: Corpus, feature: str) -> None:
    """Scenarios start at a Scenario line whose preceding line holds the tags, the first of them @AT_VCS_nnn."""
    lines = feature.splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith(("Scenario", "Scenario Outline")) and i > 0 and lines[i - 1].strip().startswith("@"):
            tags = lines[i - 1].split()
            ats = [t for t in tags if t.startswith("@AT_VCS_")]
            if not ats:
                continue
            at = "AT-VCS-" + ats[0].removeprefix("@AT_VCS_")
            block_end = next((j for j in range(i + 1, len(lines)) if lines[j].strip().startswith("@")), len(lines))
            c.definitions[at].append(Definition(at, FEATURE, "\n".join(lines[i - 1: block_end])))
            c.scenarios.append(Scenario(at, tags, "@confirmed" in tags))
    for tag in re.findall(r"@((?:REQ|DEC|UC|VER)_VCS_\d+)", feature):
        prefix, _, num = tag.split("_")
        c.references.append((f"{prefix}-VCS-{num}", FEATURE))
    c.shorthands += [(m.group(0), FEATURE) for m in SHORTHAND_RE.finditer(feature)]


def _read_tests(tests: Path) -> list[tuple[str, str]]:
    found = []
    for path in sorted(tests.rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                found.append((node.name, path.name))
    return found


def _read_modules(src: Path) -> dict[str, list[str] | None]:
    """Module path (from the parent of src) -> IDs of its docstring line „Trace: …”, or None without one."""
    modules = {}
    for path in sorted(src.rglob("*.py")):
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
        m = TRACE_LINE_RE.search(doc)
        modules[str(path.relative_to(src.parent))] = expand_refs(m.group(1)) if m else None
    return modules
