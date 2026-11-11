"""REQ-VCS-211: tests without an oracle, on the real tests and on small examples (DES-VCS-084)."""

from __future__ import annotations

from pathlib import Path

import pytest

from verification.oracle_rules import tests_without_oracle

TESTS = Path(__file__).resolve().parent


def test_req_vcs_211_tests_have_an_oracle():
    sources = {str(p.relative_to(TESTS)): p.read_text(encoding="utf-8") for p in sorted(TESTS.rglob("*.py"))}
    found = tests_without_oracle(sources)
    assert not found, "\n" + "\n".join(found)


def test_req_vcs_211_checker_reports_test_without_oracle():
    sources = {"test_a.py": "def test_x():\n    run()\n    settle()\n"}
    assert tests_without_oracle(sources) == ["test_a.py::test_x: REQ-VCS-211: test nie ma wyroczni"]


@pytest.mark.parametrize("body", [
    "assert run() == 1",
    "with pytest.raises(ValueError):\n        run()",
    "raises(ValueError, run)",
    "with pytest.warns(UserWarning):\n        run()",
    "pytest.fail('unreachable')",
])
def test_req_vcs_211_checker_accepts_direct_oracles(body):
    assert tests_without_oracle({"test_a.py": f"def test_x():\n    {body}\n"}) == []


def test_req_vcs_211_checker_accepts_oracle_in_helper_chain():
    sources = {
        "test_a.py": "def test_x(world):\n    world.check_rows()\n",
        "world.py": "class World:\n    def check_rows(self):\n        _ok(self.rows)\n",
        "conftest.py": "def _ok(rows):\n    assert rows\n",
    }
    assert tests_without_oracle(sources) == []


def test_req_vcs_211_checker_reports_helper_chain_without_oracle():
    sources = {
        "test_a.py": "def test_x(world):\n    world.check_rows()\n",
        "world.py": "class World:\n    def check_rows(self):\n        _log(self.rows)\n",
        "conftest.py": "def _log(rows):\n    print(rows)\n",
    }
    assert tests_without_oracle(sources) == ["test_a.py::test_x: REQ-VCS-211: test nie ma wyroczni"]


def test_req_vcs_211_checker_reports_only_test_functions():
    """Tests are what pytest collects: test_… functions in test_*.py files, also in subfolders."""
    sources = {
        "world.py": "def make_repo():\n    return 1\n",
        "verification/corpus.py": "def test_id(name):\n    return name\n",
        "ui/test_b.py": "def test_y():\n    run()\n",
    }
    assert tests_without_oracle(sources) == ["ui/test_b.py::test_y: REQ-VCS-211: test nie ma wyroczni"]
