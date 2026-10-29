import hashlib, importlib.util, json, os, sys
from pathlib import Path
from dataclasses import replace

repo=Path('/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial')
pkg=repo/'packages/vcs_lite'
sys.path.insert(0,str(pkg/'src'))
script=pkg/'docs/evidence/archive-trial/p3/procedure.py'
spec=importlib.util.spec_from_file_location('p3review',script)
p3=importlib.util.module_from_spec(spec);spec.loader.exec_module(p3)
out=Path('/tmp/p3-independent-review')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results={}
manifest=json.loads((script.parent/'manifest.json').read_text())
for group in ('source_test_script_config_sha256','evidence_and_document_sha256'):
    results[group]={'count':len(manifest[group]),'mismatches':[k for k,v in manifest[group].items() if sha(pkg/k)!=v]}
report=json.loads((script.parent/'ready-final.json').read_text())
cohorts={n:Path(s['path']) for n,s in report['cohorts'].items()}
results['current_report_applicable']=p3.applicable(report,cohorts)
results['manifest_code_equals_current']=manifest['source_test_script_config_sha256']==p3.code_identity()
results['report_code_equals_manifest']=report['code']==manifest['source_test_script_config_sha256']
index=Path(manifest['full_regression']['index_export'])/'packages/vcs_lite'
results['index_exists']=index.exists()
results['index_code_mismatches']=[k for k,v in manifest['source_test_script_config_sha256'].items() if not (index/k).is_file() or sha(index/k)!=v]
results['retained_fixture_mismatches']=[]
for n,p in cohorts.items():
    for f in (script.parent/'final-data'/n).rglob('*'):
        if f.is_file() and sha(f)!=sha(p.parent/f.relative_to(script.parent/'final-data'/n)):
            results['retained_fixture_mismatches'].append(str(f))

# Independent cases, always own fresh fixtures. No writes to candidate or retained fixture.
fresh=p3.create_fixture(out/'probe-fixture')
assert p3.switch(fresh)['ready']
baseline=p3.assess(fresh)
note=next((fresh['pilot'].parent/'notes').glob('*.md'))
raw=note.read_bytes();note.write_bytes(raw+b'new note\n')
results['note_change_invalidates_old_report']=not p3.applicable(baseline,fresh)
note.write_bytes(raw)
intents_path=fresh['pilot'].parent/'intents.json'
intents_raw=intents_path.read_bytes()
intents=json.loads(intents_raw)
intents['stale_new']['resolution']=None
p3.write_json(intents_path,intents)
results['reopened_intent_invalidates_old_report']=not p3.applicable(baseline,fresh)
assert not p3.assess(fresh)['ready']
intents_path.write_bytes(intents_raw)

# Missing evidence of conscious refresh is accepted despite claimed resolved schedule.
intents=json.loads(intents_raw);del intents['stale_new']['refresh_decision']
p3.write_json(intents_path,intents)
results['resolved_without_refresh_decision_ready']=p3.assess(fresh)['ready']
intents_path.write_bytes(intents_raw)

# Every write boundary of the separate intent journal is interrupted before publication.
original=p3.write_json
crashes=[]
for boundary in range(1,11):
    fixture=p3.create_fixture(out/f'crash-{boundary}')
    count=[0]
    def fail(path,value):
        count[0]+=1
        if count[0]==boundary:raise OSError('independent journal fault')
        return original(path,value)
    p3.write_json=fail
    partial=p3.switch(fixture)
    p3.write_json=original
    final=p3.switch(fixture)
    crashes.append({'boundary':boundary,'partial_ready':partial['ready'],'partial_failures':partial.get('failures'), 'retry_ready':final['ready'], 'receipts':{n:len(json.loads(p.read_text())['archive_v1']['receipts']) for n,p in fixture.items()}})
    assert not partial['ready'] and final['ready']
    assert all(v==4 for v in crashes[-1]['receipts'].values())
results['journal_write_boundary_crashes']=crashes

# Invalid journal reaches a concrete failure before final report, after prior cohort completes.
bad=p3.create_fixture(out/'invalid-journal')
path=bad['control'].parent/'intents.json'
items=json.loads(path.read_text());del items['legacy']['revision'];p3.write_json(path,items)
try:
    outcome=p3.switch(bad)
except Exception as exc:
    results['invalid_journal_switch']={'exception':type(exc).__name__,'message':str(exc),'partial':p3.assess(bad)}
else:results['invalid_journal_switch']={'report':outcome}
results['runtime']={'python':sys.version,'vcs_package':str(__import__('vcs_lite').__file__)}
(out/'probe-results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({k:v for k,v in results.items() if k!='invalid_journal_switch'},indent=2))
print('invalid journal outcome:',results['invalid_journal_switch'].get('exception','report'))
