"""DEC-VCS-142: the after-the-fact check of `Verified:` trailers on throwaway repositories (DES-VCS-088)."""

from __future__ import annotations

import importlib.util
import os
from collections.abc import Callable
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("check_verified", TOOLS / "check_verified.py")
check_verified = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_verified)

PKG = "packages/vcs_lite"
CO_AUTHOR = "Co-Authored-By: Test <test@example.invalid>"


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch, tmp_path):
    """The tool runs git with the caller's environment: keep the user's git config and outer repositories out."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))


def _stage(repo, files: dict[str, str]) -> str:
    """Writes and stages the files; returns the index tree, as the caller computes it before exporting the copy."""
    for rel, text in files.items():
        repo.write(rel, text)
    repo.git("add", "-A")
    return repo.git("write-tree").decode().strip()


def _commit(repo, *trailers: str) -> str:
    """Commits the index with the trailers in the last paragraph; returns the short sha."""
    repo.git("commit", "-q", "-m", "przyrost", *(["-m", "\n".join(trailers)] if trailers else []))
    return repo.git("rev-parse", "--short", "HEAD").decode().strip()


def _verified(tree: str, code: int = 0, tests: str = "5") -> str:
    return f"Verified: coverage_review={code} tests={tests} tree={tree}"


def _base(repo) -> str:
    _stage(repo, {"README.md": "x\n"})
    return _commit(repo)


def _check(capsys, *argv: str) -> tuple[int | str, list[str]]:
    """Exit code and stdout lines; argparse errors end with SystemExit."""
    try:
        code = check_verified.main(list(argv))
    except SystemExit as stop:
        code = stop.code
    return code, capsys.readouterr().out.splitlines()


def test_des_vcs_088_check_accepts_commit_with_matching_trailer(repo, capsys, monkeypatch):
    base = _base(repo)
    tree = _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    _commit(repo, _verified(tree), CO_AUTHOR)
    monkeypatch.chdir(repo.path)   # --repo defaults to the current folder
    assert _check(capsys, "--range", f"{base}..HEAD") == (0, [])


def _no_trailer(repo) -> tuple[list[str], Callable[[], str]]:
    _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    return [CO_AUTHOR], lambda: "brak trailera Verified"


def _failed_review(repo):
    tree = _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    return [_verified(tree, code=3), CO_AUTHOR], lambda: "coverage_review=3, oczekiwano 0"


def _tree_before_more_staging(repo):
    reviewed = _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    _stage(repo, {f"{PKG}/tests/test_m.py": "def test_x():\n    assert True\n"})   # staged after the review
    return ([_verified(reviewed), CO_AUTHOR],
            lambda: f"tree={reviewed} różne od drzewa commita {repo.git('rev-parse', 'HEAD^{tree}').decode().strip()}")


def _two_trailers(repo):
    tree = _stage(repo, {f"{PKG}/tests/test_m.py": "def test_x():\n    assert True\n"})
    return [_verified(tree), _verified(tree, tests="6"), CO_AUTHOR], lambda: "liczba trailerów Verified: 2, oczekiwano jednego"


def _malformed(repo):
    _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    return ["Verified: ok", CO_AUTHOR], lambda: "nieczytelny trailer Verified: ok"


@pytest.mark.parametrize("case", [_no_trailer, _failed_review, _tree_before_more_staging, _two_trailers, _malformed],
                         ids=lambda case: case.__name__.strip("_"))
def test_des_vcs_088_check_reports_each_violation(repo, capsys, case):
    base = _base(repo)
    trailers, description = case(repo)
    sha = _commit(repo, *trailers)
    assert _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path)) == (
        1, [f"{sha}: DES-VCS-088: {description()}"])


def test_des_vcs_088_check_skips_commits_outside_src_and_tests(repo, capsys):
    base = _base(repo)
    _stage(repo, {f"{PKG}/docs/SPEC.md": "x\n", f"{PKG}/README.md": "x\n"})
    _commit(repo, CO_AUTHOR)                                    # documents only: skipped
    tree = _stage(repo, {f"{PKG}/tests/test_m.py": "def test_x():\n    assert True\n"})
    _commit(repo, _verified(tree), CO_AUTHOR)                   # checked and correct
    _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    unverified = _commit(repo, CO_AUTHOR)                       # checked, no trailer
    _stage(repo, {f"{PKG}/srcx/m.py": "x = 1\n", "other/src/m.py": "x = 1\n"})
    _commit(repo)                                               # neither <package>/src/ nor <package>/tests/
    assert _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path)) == (
        1, [f"{unverified}: DES-VCS-088: brak trailera Verified"])


def test_des_vcs_088_check_covers_commits_that_change_only_tools(repo, capsys):
    """DEC-VCS-156: a change of the gate's own tools is reviewed like the product and the tests."""
    base = _base(repo)
    _stage(repo, {f"{PKG}/tools/t.py": "x = 1\n"})
    sha = _commit(repo, CO_AUTHOR)
    assert _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path)) == (
        1, [f"{sha}: DES-VCS-088: brak trailera Verified"])


def test_des_vcs_088_check_takes_package_paths_from_option(repo, capsys):
    base = _base(repo)
    _stage(repo, {"app/src/m.py": "x = 1\n"})
    sha = _commit(repo)
    assert _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path), "--package", "app") == (
        1, [f"{sha}: DES-VCS-088: brak trailera Verified"])
    assert _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path)) == (0, [])


@pytest.mark.parametrize("revisions, cause", [
    (None, "--range"),
    ("HEAD", "nie ma postaci A..B"),
    ("{base}...HEAD", "nie ma postaci A..B"),
    ("..HEAD", "nie ma postaci A..B"),
    ("{base}..", "nie ma postaci A..B"),
    ("nope..HEAD", "nieznana wersja 'nope'"),
    ("outside", "nie jest repozytorium gita"),
])
def test_des_vcs_088_check_rejects_invalid_invocation_with_exit_2(repo, capsys, tmp_path, revisions, cause):
    base = _base(repo)
    _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    _commit(repo)                                               # a violation, so 2 cannot come from a pass
    folder = repo.path
    if revisions == "outside":
        folder, revisions = tmp_path / "not-a-repo", f"{base}..HEAD"
        folder.mkdir()
    argv = ["--repo", str(folder)] + ([] if revisions is None else ["--range", revisions.format(base=base)])
    try:
        code = check_verified.main(argv)
    except SystemExit as stop:
        code = stop.code
    out, err = capsys.readouterr()
    assert (code, out) == (2, "")
    assert cause in err, err                                    # the message names the cause, not a later git failure


def _snapshot(git_dir: Path) -> dict[str, tuple[bytes, int]]:
    return {p.relative_to(git_dir).as_posix(): (p.read_bytes() if p.is_file() else b"", p.stat().st_mtime_ns)
            for p in sorted(git_dir.rglob("*"))}


def test_des_vcs_088_check_leaves_repository_untouched(repo, capsys):
    base = _base(repo)
    _stage(repo, {f"{PKG}/src/vcs_lite/m.py": "x = 1\n"})
    _commit(repo)
    repo.write(f"{PKG}/src/vcs_lite/m.py", "x = 2\n")           # a working tree change, so a refreshed index would differ
    before = _snapshot(repo.path / ".git")
    code, out = _check(capsys, "--range", f"{base}..HEAD", "--repo", str(repo.path))
    assert (code, len(out)) == (1, 1)
    assert _snapshot(repo.path / ".git") == before
