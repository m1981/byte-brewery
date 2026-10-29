"""Independent negative cases; imports reviewed candidate, writes only pytest tmp_path."""
import importlib.util
import json
from pathlib import Path

SCRIPT = Path('/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial/packages/vcs_lite/docs/evidence/archive-trial/p3/procedure.py')
spec = importlib.util.spec_from_file_location('independent_p3', SCRIPT)
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)

def test_r1_invalid_known_intent_returns_partial_report_and_can_resume(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    journal = cohorts['control'].parent/'intents.json'
    initial = json.loads(journal.read_text())
    damaged = json.loads(journal.read_text())
    del damaged['legacy']['revision']
    p3.write_json(journal, damaged)
    report = p3.switch(cohorts)
    assert report['ready'] is False
    assert report['cohorts']['pilot']['ready'] is True
    assert report['cohorts']['control']['ready'] is False
    assert 'control' in report['failures']
    pilot = cohorts['pilot'].read_bytes()
    p3.write_json(journal, initial)
    assert p3.switch(cohorts)['ready'] is True
    assert cohorts['pilot'].read_bytes() == pilot

def test_r2_missing_refresh_evidence_should_not_get_a_new_pass(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    old = p3.switch(cohorts)
    assert old['ready'] is True
    journal = cohorts['control'].parent/'intents.json'
    value = json.loads(journal.read_text())
    del value['stale_new']['refresh_decision']
    p3.write_json(journal, value)
    assert not p3.applicable(old, cohorts)
    # Desired strengthening: assess must require the evidence settle itself requires.
    assert p3.assess(cohorts)['ready'] is False
