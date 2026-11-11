"""Golden master: old tests/traceability.py (HEAD) vs tests/verification on the same corpus."""
import sys
from pathlib import Path
root, old_dir = Path(sys.argv[1]), sys.argv[2]
sys.path[:0] = [old_dir, str(root / "tests")]
import traceability as old
from verification import trace_rules as rules
from verification.corpus import load_corpus
from verification.trace_graph import req_to_tests
from verification.trace_matrix import render_matrix
args = (root / "docs", root / "src" / "vcs_lite", root / "tests")
co, cn = old.load_corpus(*args), load_corpus(*args)
diffs = 0
for n in range(200, 207):
    a, b = getattr(old, f"check_{n}")(co), getattr(rules, f"check_{n}")(cn)
    print(f"check_{n}: {'identyczne' if a == b else 'RÓŻNE'} ({len(a)} zgłoszeń)"); diffs += a != b
for w in ([], ["ostrzeżenie próbne"]):
    a, b = old.render_matrix(co, w), render_matrix(cn, w)
    print(f"render_matrix(warnings={w}): {'identyczne' if a == b else 'RÓŻNE'} ({len(a)} znaków)"); diffs += a != b
a, b = {k: v for k, v in old.req_to_tests(co).items()}, {k: v for k, v in req_to_tests(cn).items()}
print("req_to_tests:", "identyczne" if a == b else "RÓŻNE"); diffs += a != b
print("korpus (definicje, odwołania, skróty, scenariusze, testy, moduły):",
      "identyczny" if (co.references, co.shorthands, co.tests, co.modules, [(s.at, s.tags, s.confirmed) for s in co.scenarios],
                       {k: [(d.source, d.text) for d in v] for k, v in co.definitions.items()})
      == (cn.references, cn.shorthands, cn.tests, cn.modules, [(s.at, s.tags, s.confirmed) for s in cn.scenarios],
          {k: [(d.source, d.text) for d in v] for k, v in cn.definitions.items()}) else "RÓŻNY")
sys.exit(1 if diffs else 0)
