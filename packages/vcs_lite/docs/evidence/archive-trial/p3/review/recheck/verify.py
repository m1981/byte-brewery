import hashlib, importlib.util, json, sys
from pathlib import Path
out=Path('/tmp/p3-independent-review/recheck').resolve()
pkg=out/'final/packages/vcs_lite'
sys.path.insert(0,str(pkg/'src'))
script=pkg/'docs/evidence/archive-trial/p3/procedure.py'
spec=importlib.util.spec_from_file_location('corrected_p3',script)
p3=importlib.util.module_from_spec(spec);spec.loader.exec_module(p3)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((script.parent/'manifest.json').read_text())
r={}
for group in ('source_test_script_config_sha256','evidence_and_document_sha256'):
    r[group]={'count':len(manifest[group]),'mismatches':[p for p,h in manifest[group].items() if sha(pkg/p)!=h]}
code=p3.code_identity()
r['final_code_equals_manifest']=code==manifest['source_test_script_config_sha256']
r['db3_code_equals_final']=all(sha(out/'candidate/packages/vcs_lite'/p)==h for p,h in code.items())
report=json.loads((script.parent/'ready-final.json').read_text())
cohorts={n:Path(s['path']) for n,s in report['cohorts'].items()}
r['ready_final_code_equals_current']=code==report['code']
r['current_report_applicable']=p3.applicable(report,cohorts)
index=Path(manifest['full_regression']['index_export'])/'packages/vcs_lite'
r['regression_export_mismatches']=[p for p,h in code.items() if not (index/p).is_file() or sha(index/p)!=h]
r['retained_data']={}
for name,path in cohorts.items():
    retained=script.parent/'final-data'/name
    actual={str(p.relative_to(path.parent)):sha(p) for p in path.parent.rglob('*') if p.is_file() and p.name!='settings.json.lock'}
    saved={str(p.relative_to(retained)):sha(p) for p in retained.rglob('*') if p.is_file()}
    r['retained_data'][name]={'exact_file_set_and_bytes':actual==saved,'files':saved}
old=json.loads((out.parent/'candidate/packages/vcs_lite/docs/evidence/archive-trial/p3/ready-final.json').read_text())
old_cohorts={n:Path(s['path']) for n,s in old['cohorts'].items()}
r['old_report_inapplicable_after_code_change']=not p3.applicable(old,old_cohorts)

# More malformed shapes than the author's tests: validate before using command fields.
damages=[('legacy', 'revision', False),('legacy','resolution',[]),('lost_ack','id',None),
         ('lost_ack','action',{}),('retry_after_restore','path','  '),('stale_new','revision',[]) ]
r['extra_invalid_records']=[]
for i,(kind,field,value) in enumerate(damages):
    cs=p3.create_fixture(out/f'bad-record-{i}')
    journal=cs['control'].parent/'intents.json'
    initial=json.loads(journal.read_text());bad=json.loads(journal.read_text());bad[kind][field]=value
    p3.write_json(journal,bad)
    partial=p3.switch(cs)
    pilot=cs['pilot'].read_bytes()
    assert not partial['ready'] and partial['cohorts']['pilot']['ready'] and 'control' in partial['failures']
    p3.write_json(journal,initial)
    assert p3.switch(cs)['ready'] and cs['pilot'].read_bytes()==pilot
    r['extra_invalid_records'].append({'kind':kind,'field':field,'value':value,'partial_then_retry':True})

# New validator must not reject the durable refresh decision before final journal resolution.
orig=p3.write_json
r['journal_faults']=[]
for boundary in range(1,11):
    cs=p3.create_fixture(out/f'journal-fault-{boundary}')
    count=[0]
    def fail(path,value):
        count[0]+=1
        if count[0]==boundary:raise OSError('independent re-review journal failure')
        return orig(path,value)
    p3.write_json=fail
    partial=p3.switch(cs)
    p3.write_json=orig
    final=p3.switch(cs)
    assert not partial['ready'] and final['ready']
    assert all(len(json.loads(p.read_text())['archive_v1']['receipts'])==4 for p in cs.values())
    r['journal_faults'].append({'boundary':boundary,'partial_then_retry':True,'receipts_each':4})
(out/'verification.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2))
