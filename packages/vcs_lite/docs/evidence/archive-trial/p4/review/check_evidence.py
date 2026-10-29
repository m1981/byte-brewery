"""Independent hash/tree and test-transition audit of closed P4 candidate."""
from pathlib import Path
import hashlib, json, subprocess, ast
R=Path('/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial')
E=R/'packages/vcs_lite/docs/evidence/archive-trial/p4'
COMMIT='7e2c1fd0030d5e696846641fcbb0dd257001d2f7'
def git(*args):return subprocess.check_output(['git','-C',str(R),*args])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert git('rev-parse','HEAD').decode().strip()==COMMIT
assert not git('status','--porcelain')
m=json.loads((E/'manifest.json').read_text());binding=json.loads((E/'execution-binding.json').read_text())
export=Path(m['regression']['exact_index_export'])
assert binding['files']==m['code_tests_config_scripts']
for category,base in [('code_tests_config_scripts',R),('documents',R),('evidence',E)]:
    for name,expected in m[category].items():
        p=base/name;assert sha(p)==expected,(category,name)
        relative=str(p.relative_to(R));assert hashlib.sha256(git('show',COMMIT+':'+relative)).hexdigest()==expected
        if category=='code_tests_config_scripts':assert sha(export/name)==expected
actual={str(p.relative_to(R)) for d in ['src','tests'] for p in (R/'packages/vcs_lite'/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
actual.update(['pyproject.toml','packages/vcs_lite/pyproject.toml'])
actual.update(str(p.relative_to(R)) for p in E.glob('*.py'))
assert actual==set(binding['files']),(actual-set(binding['files']),set(binding['files'])-actual)
g=json.loads((E/'p3-gate.json').read_text());res=json.loads((E/'result.json').read_text())
assert g['ready'] and g['bindings_ok'] and res['gate_sha256']==sha(E/'p3-gate.json')
for name,c in g['cohorts'].items():
    assert c['ready'] and not c['errors']
    assert c['sha256']==sha(E/'input'/name/'settings.json')==res['cohorts'][name]['input_sha256']
    assert sha(E/'final-data'/name/'settings.json')==res['cohorts'][name]['final_sha256']
    assert sha(E/'final-data'/name/'intents.json')==c['intents_sha256']
    for note,h in c['notes'].items():
        # P3 notes map uses relative note path.
        p=E/'final-data'/name/note
        if not p.exists():p=E/'final-data'/name/'notes'/note
        assert sha(p)==h
for path,h in g['code'].items():
    assert hashlib.sha256(git('show','trial-archive-p3:packages/vcs_lite/'+path)).hexdigest()==h, path

def functions(ref):
    found={}
    names=git('ls-tree','-r','--name-only',ref,'packages/vcs_lite/tests').decode().splitlines()
    for name in names:
        if not name.endswith('.py') or not Path(name).name.startswith('test_'):continue
        tree=ast.parse(git('show',ref+':'+name))
        for node in ast.walk(tree):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name.startswith('test_'):
                found[name+'::'+node.name]=ast.dump(node,include_attributes=False)
    return found
old,new=functions('trial-archive-p3'),functions(COMMIT)
transition=json.loads((E/'test-transition-map.json').read_text())
computed={'removed':sorted(old.keys()-new.keys()),'added':sorted(new.keys()-old.keys()),
          'changed':sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])}
for key in ['removed','added']:assert computed[key]==transition[key]
missing=set(computed['changed'])-set(transition['changed'])
assert missing=={'packages/vcs_lite/tests/core/test_archive_compatibility.py::test_req_vcs_047_invalid_state_is_rejected_without_rewriting','packages/vcs_lite/tests/core/test_archive_compatibility.py::test_req_vcs_049_preferences_cannot_change_protected_metadata'}
assert set(transition['changed']).issubset(computed['changed'])
unchanged=sum(old[k]==new[k] for k in old.keys()&new.keys())
assert unchanged==650 and transition['unchanged_function_count']==652
print(json.dumps({'passed':True,'candidate':COMMIT,'bound_files':len(binding['files']),
 'evidence_files':len(m['evidence']),'exact_regression_export':str(export),
 'P3_gate_and_input':True,'transition':{k:len(v) for k,v in computed.items()},'transition_map_omits_decorator_changes':sorted(missing),'actual_unchanged_functions':unchanged}))

audit={'candidate':COMMIT,'baseline':'trial-archive-p3','method':'AST of top-level test_* functions in test_*.py, including decorators and parameter values; excludes traceability.py::test_id helper','removed':computed['removed'],'added':computed['added'],'changed':computed['changed'],'unchanged_functions':unchanged,'candidate_map_declared':{'changed':14,'unchanged':652},'omitted_decorator_changes':{key:('unsupported schema changes from 3 to 4, because 3 is now supported' if '047' in key else 'removed retired/archive_enabled dataclass fields; protected archived_repos/rootdir/extra_json remain tested') for key in sorted(missing)},'assessment':'Both changes are contract-consistent; documentary count correction only, code/tests unchanged.'}
Path('/tmp/p4-independent-review/test-transition-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
