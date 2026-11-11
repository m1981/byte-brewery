"""REQ-VCS-209: documents reachable from the start prompt, relative links and anchors that resolve.

Pure: takes file names and texts, returns findings. Paths are POSIX paths relative to docs/; a target that leaves
docs/ starts with "../". Design: DES-VCS-085.
"""

from __future__ import annotations

import posixpath
import re
from collections import Counter, deque
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote

LINKABLE_SUFFIXES = (".md", ".html")   # files whose links are followed; every other file is a leaf
EXCEPTIONS_HEADING = "Wyjątki osiągalności dokumentów"

FENCE_RE = re.compile(r"^(```|~~~)[^\n]*\n.*?^\1[ \t]*$", re.M | re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
SCRIPT_RE = re.compile(r"<script\b.*?</script\s*>", re.S | re.I)
MD_LINK_RE = re.compile(r"\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
ATTR_LINK_RE = re.compile(r"\b(?:href|src)\s*=\s*[\"']([^\"']+)[\"']", re.I)
ANCHOR_ATTR_RE = re.compile(r"\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
HEADING_RE = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", re.M)
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")   # http:, https:, mailto:, data: and any other scheme


@dataclass(frozen=True)
class DocReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Link:
    raw: str            # as written, for the message
    target: str         # resolved path relative to docs/; "../…" when outside
    anchor: str         # decoded fragment, "" without one


def check(files: set[str], texts: Mapping[str, str], start: str, exceptions: Mapping[str, str],
          outside_ok: Callable[[str], bool] = lambda _path: False) -> DocReport:
    """Broken links and anchors, files unreachable from start; exceptions excuse unreachable files (DES-VCS-085).

    outside_ok tells whether a target beyond docs/ ("../…") is acceptable; the caller decides what that means.
    """
    errors: set[str] = set()
    reachable = {start}
    queue = deque([start] if start in texts else [])
    while queue:
        source = queue.popleft()
        for link in links_in(source, texts[source]):
            problem = _problem(link, files, texts, outside_ok)
            if problem:
                errors.add(f"{source}: REQ-VCS-209: {problem}")
            if link.target in files and link.target not in reachable:   # a broken anchor still reaches its file
                reachable.add(link.target)
                if link.target in texts:
                    queue.append(link.target)
    warnings = []
    for path, reason in sorted(exceptions.items()):
        if not reason.strip():
            errors.add(f"{path}: REQ-VCS-209: wyjątek bez powodu")
        elif path not in files:
            warnings.append(f"{path}: REQ-VCS-209: wyjątek dla nieistniejącego pliku")
        elif path in reachable:
            warnings.append(f"{path}: REQ-VCS-209: wyjątek zbędny, plik jest osiągalny")
    errors |= {f"{path}: REQ-VCS-209: plik nieosiągalny od {start}" for path in files - reachable - exceptions.keys()}
    return DocReport(sorted(errors), warnings)


def links_in(source: str, text: str) -> Iterator[Link]:
    """Relative links of a document, outside code; other schemes are skipped."""
    for raw in [*MD_LINK_RE.findall(_linkable_text(source, text)), *ATTR_LINK_RE.findall(_linkable_text(source, text))]:
        if SCHEME_RE.match(raw):
            continue
        path, _, anchor = raw.partition("#")
        path = unquote(path.split("?")[0])
        target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
        yield Link(raw, target, unquote(anchor))


def anchors_in(path: str, text: str) -> set[str]:
    """Explicit id/name attributes, and for Markdown the GitHub identifiers of its headings."""
    found = set(ANCHOR_ATTR_RE.findall(text))
    if path.endswith(".md"):
        seen: Counter[str] = Counter()
        for heading in HEADING_RE.findall(FENCE_RE.sub("", text)):   # code spans keep their text in the identifier
            slug = github_slug(heading)
            found.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
            seen[slug] += 1
    return found


def github_slug(heading: str) -> str:
    """Lower case; drop every character but letters, digits, '_', '-' and spaces; spaces become '-'."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def exceptions_from(design: str) -> dict[str, str]:
    """Rows of the table under the heading „Wyjątki osiągalności dokumentów”: path (backticks dropped) -> reason."""
    lines = design.splitlines()
    heading = next((i for i, line in enumerate(lines)
                    if line.startswith("#") and line.lstrip("#").strip() == EXCEPTIONS_HEADING), None)
    if heading is None:
        return {}
    rows = []
    for line in lines[heading + 1:]:
        if line.startswith("|"):
            rows.append(line)
        elif rows or line.startswith("#"):
            break
    found = {}
    for row in rows[2:]:   # header and separator
        path, reason = (cell.strip() for cell in row.strip().strip("|").split("|", 1))
        found[path.strip("`")] = reason.strip().rstrip("|").strip()
    return found


def _problem(link: Link, files: set[str], texts: Mapping[str, str], outside_ok: Callable[[str], bool]) -> str | None:
    if link.target == ".." or link.target.startswith("../"):
        return None if outside_ok(link.target) else f"odsyłacz „{link.raw}” wskazuje nieistniejący plik"
    if link.target not in files:
        return f"odsyłacz „{link.raw}” wskazuje nieistniejący plik"
    if link.anchor and link.target in texts and link.anchor not in anchors_in(link.target, texts[link.target]):
        return f"kotwica „{link.raw}” nie ma nagłówka"
    return None


def _without_code(markdown: str) -> str:
    return INLINE_CODE_RE.sub("", FENCE_RE.sub("", markdown))


def _linkable_text(path: str, text: str) -> str:
    """Markdown without code blocks and spans; HTML without scripts, whose strings are not links."""
    return _without_code(text) if path.endswith(".md") else SCRIPT_RE.sub("", text)
