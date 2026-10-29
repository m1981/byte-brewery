"""P3 procedure tests against actual settings files, including negative readiness cases."""
from dataclasses import replace
import importlib.util
import json
from pathlib import Path

import pytest
from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore

SCRIPT = Path(__file__).resolve().parents[2]/'docs/evidence/archive-trial/p3/procedure.py'
spec = importlib.util.spec_from_file_location('p3_procedure', SCRIPT)
p3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p3)


def complete(cohorts):
    for path in cohorts.values():
        store = SettingsStore(path)
        service = ArchiveService(store)
        service.migrate_batch(store.load(), 100)
        service.enable(store.load())
        intents = json.loads((path.parent/'intents.json').read_text())
        service.execute(store.load(), 'archive', intents['stale_new']['path'], 'new-ghost')
        for kind, item in intents.items():
            item['resolution'] = {'legacy': 'refused', 'lost_ack': 'replayed',
                                  'retry_after_restore': 'replayed_active', 'stale_new': 'refused_then_refreshed'}[kind]
        intents['stale_new']['refresh_decision'] = 'Explicit refresh recorded in this completed test fixture'
        p3.write_json(path.parent/'intents.json', intents)


@pytest.mark.parametrize('fault', ['off', 'missing_catalog', 'pending', 'missing_cohort', 'invalid_cohort', 'open_intent', 'missing_intent', 'same_file'])
def test_at_vcs_081_readiness_rejects_incomplete_material(tmp_path, fault):
    cohorts = p3.create_fixture(tmp_path/'trial')
    complete(cohorts)
    assert p3.assess(cohorts)['ready']
    path = cohorts['control']
    data = json.loads(path.read_text())
    if fault == 'off': data['archive_enabled'] = False
    elif fault == 'missing_catalog': data['archive_v1']['entries'].pop(str(tmp_path/'trial/repos/new-from-b1'))
    elif fault == 'pending': data['archive_v1']['pending'] = [{'path': str(tmp_path/'trial/repos/alpha'), 'name': 'alpha'}]
    elif fault == 'missing_cohort': path.unlink()
    elif fault == 'invalid_cohort': data['schema_version'] = 3
    elif fault in ('open_intent', 'missing_intent'):
        intents = json.loads((path.parent/'intents.json').read_text())
        if fault == 'open_intent': intents['legacy']['resolution'] = None
        else: del intents['legacy']
        p3.write_json(path.parent/'intents.json', intents)
    elif fault == 'same_file': cohorts['control'] = cohorts['pilot']
    if fault in ('off', 'missing_catalog', 'pending', 'invalid_cohort'): p3.write_json(path, data)
    report = p3.assess(cohorts)
    assert not report['ready'], fault


def test_req_vcs_056_stale_pass_rejected_after_preference_change(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    complete(cohorts)
    report = p3.assess(cohorts)
    assert report['ready'] and p3.applicable(report, cohorts)
    store = SettingsStore(cohorts['pilot'])
    store.save(replace(store.load(), markdown_theme='dark'))
    assert not p3.applicable(report, cohorts)
    fresh = p3.assess(cohorts)
    assert fresh['ready'] and p3.applicable(fresh, cohorts)


def test_at_vcs_079_interrupted_switch_preserves_completed_cohort_and_notes(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    notes = {p: p.read_bytes() for p in (tmp_path/'trial').glob('*/notes/*')}
    before = p3.assess(cohorts)
    assert before['cohorts']['pilot']['enabled'] and not before['cohorts']['control']['enabled']
    def interrupt(name):
        if name == 'control': raise OSError('controlled interruption between cohorts')
    partial = p3.switch(cohorts, interrupt)
    assert not partial['ready'] and partial['cohorts']['pilot']['ready']
    assert not partial['cohorts']['control']['ready'] and 'control' in partial['failures']
    pilot_bytes = cohorts['pilot'].read_bytes()
    final = p3.switch(cohorts)
    assert final['ready'] and cohorts['pilot'].read_bytes() == pilot_bytes
    for p, raw in notes.items(): assert p.read_bytes() == raw
    for path in cohorts.values():
        state = SettingsStore(path).load()
        meta = json.loads(state.extra_json)['archive_v1']
        assert meta['entries'][str(tmp_path/'trial/repos/new-from-b1')] == 'new-from-b1'
        assert str(tmp_path/'trial/repos/beta') in state.archived_repos
    assert p3.switch(cohorts) == final


def test_at_vcs_080_known_intents_resolve_without_reexecuting_archive(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    old = {name: json.loads(SettingsStore(path).load().extra_json)['archive_v1']['receipts'] for name,path in cohorts.items()}
    report = p3.switch(cohorts)
    assert report['ready']
    for name, path in cohorts.items():
        current = SettingsStore(path).load()
        meta = json.loads(current.extra_json)['archive_v1']
        assert 'alpha' in current.repos
        assert all(meta['receipts'][key] == value for key,value in old[name].items())
        assert len(meta['receipts']) == 4
        intents = report['cohorts'][name]['intents']
        assert all(item['resolution'] for item in intents.values())
        assert 'zmieniły' in intents['stale_new']['reason']
        assert 'refresh_decision' in intents['stale_new']


def test_req_vcs_054_empty_pending_still_discovers_new_b1_entry(tmp_path):
    cohorts = p3.create_fixture(tmp_path/'trial')
    assert p3.switch(cohorts)['ready']
    store = SettingsStore(cohorts['control'])
    store.save(replace(store.load(), repos=store.load().repos+('later',)))
    assert not p3.assess(cohorts)['ready']
    assert p3.switch(cohorts)['ready']
    assert 'later' in json.loads(store.load().extra_json)['archive_v1']['entries'].values()


def test_req_vcs_054_write_error_keeps_partial_state_and_retry(tmp_path, monkeypatch):
    cohorts = p3.create_fixture(tmp_path/'trial')
    raw = cohorts['control'].read_bytes()
    original = SettingsStore._write_atomically
    def fail_control(self, payload):
        if self.path == cohorts['control']: raise OSError('controlled disk error')
        return original(self, payload)
    monkeypatch.setattr(SettingsStore, '_write_atomically', fail_control)
    partial = p3.switch(cohorts)
    assert not partial['ready'] and partial['cohorts']['pilot']['ready']
    assert cohorts['control'].read_bytes() == raw
    monkeypatch.setattr(SettingsStore, '_write_atomically', original)
    assert p3.switch(cohorts)['ready']


def test_req_vcs_055_crash_after_command_before_resolution_replays_receipt(tmp_path, monkeypatch):
    cohorts = p3.create_fixture(tmp_path/'trial')
    original = p3.write_json
    def fail_resolution(path, value):
        if path.parent.name == 'pilot' and value['stale_new']['resolution']:
            raise OSError('lost journal confirmation')
        original(path, value)
    monkeypatch.setattr(p3, 'write_json', fail_resolution)
    assert not p3.switch(cohorts)['ready']
    raw = cohorts['pilot'].read_bytes()
    monkeypatch.setattr(p3, 'write_json', original)
    assert p3.switch(cohorts)['ready']
    assert cohorts['pilot'].read_bytes() == raw


def test_req_vcs_056_report_json_roundtrip_and_code_change(tmp_path, monkeypatch):
    cohorts = p3.create_fixture(tmp_path/'trial')
    report = json.loads(json.dumps(p3.switch(cohorts)))
    assert p3.applicable(report, cohorts)
    original = p3.code_identity()
    monkeypatch.setattr(p3, 'code_identity', lambda: {**original, 'changed.py': 'different'})
    assert not p3.applicable(report, cohorts)


@pytest.mark.parametrize('damage', ['missing_revision', 'missing_resolution', 'invalid_item'])
def test_req_vcs_054_malformed_intent_returns_partial_and_resumes(tmp_path, damage):
    cohorts = p3.create_fixture(tmp_path/'trial')
    journal = cohorts['control'].parent/'intents.json'
    initial = json.loads(journal.read_text())
    damaged = json.loads(journal.read_text())
    if damage == 'missing_revision': del damaged['legacy']['revision']
    elif damage == 'missing_resolution': del damaged['legacy']['resolution']
    else: damaged['legacy'] = None
    p3.write_json(journal, damaged)
    report = p3.switch(cohorts)
    assert not report['ready']
    assert report['cohorts']['pilot']['ready']
    assert not report['cohorts']['control']['ready']
    assert 'control' in report['failures']
    pilot = cohorts['pilot'].read_bytes()
    p3.write_json(journal, initial)
    assert p3.switch(cohorts)['ready']
    assert cohorts['pilot'].read_bytes() == pilot


@pytest.mark.parametrize('decision', [None, '', '   ', True])
def test_req_vcs_055_resolved_intent_requires_recorded_refresh_decision(tmp_path, decision):
    cohorts = p3.create_fixture(tmp_path/'trial')
    old = p3.switch(cohorts)
    assert old['ready']
    journal = cohorts['control'].parent/'intents.json'
    value = json.loads(journal.read_text())
    if decision is None: del value['stale_new']['refresh_decision']
    else: value['stale_new']['refresh_decision'] = decision
    p3.write_json(journal, value)
    before = {name:path.read_bytes() for name,path in cohorts.items()}
    assert not p3.applicable(old, cohorts)
    assert not p3.assess(cohorts)['ready']
    assert not p3.switch(cohorts)['ready']
    assert {name:path.read_bytes() for name,path in cohorts.items()} == before
