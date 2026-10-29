"""Independent P4 probes; synthetic fixtures, no writes to product."""
from pathlib import Path
from dataclasses import replace
import copy, json, tempfile, subprocess, sys, importlib.util
from unittest.mock import patch
from vcs_lite.core.settings import Settings, SettingsStore, SettingsError
from vcs_lite.core.archive import ArchiveService

REPO=Path('/Users/michal/PycharmProjects/iso-model-state/artifacts/worktrees/vcs-lite-archive-trial')
ROOT=Path(tempfile.mkdtemp(prefix='p4-r-cases-')).resolve()
count=0
def refuse(fn, store):
    global count
    raw=store.path.read_bytes() if store.path.exists() else None
    try: fn()
    except SettingsError: pass
    else: raise AssertionError('Expected SettingsError')
    assert (store.path.read_bytes() if store.path.exists() else None)==raw
    count+=1

def data(root, version=3):
    value={'rootdir':str(root),'repos':['alpha','ghost'],'schema_version':version,
      'generation':9,'archived_repos':[str(root/'beta')], 'future':{'keep':[1,2]},
      'archive_v1':{'version':1,'root':str(root),'pending':[],
        'entries':{str(root/n):n for n in ['alpha','ghost','beta']},
        'receipts':{'A':{'action':'archive','path':str(root/'alpha'),'state':'archived','generation':4},
                    'B':{'action':'restore','path':str(root/'alpha'),'state':'active','generation':5}}}}
    if version==2: value.update(archive_enabled=True,delete_retired=True)
    return value

def new(name, value):
    store=SettingsStore(ROOT/(name+'.json'));store.path.write_text(json.dumps(value));return store

# Structural refusal through read, start and attempted stale preference save.
mutations=[('missing-meta',lambda d:d.pop('archive_v1')),
 ('missing-entries',lambda d:d['archive_v1'].pop('entries')),
 ('missing-receipts',lambda d:d['archive_v1'].pop('receipts')),
 ('bad-root',lambda d:d['archive_v1'].update(root='/different')),
 ('missing-active',lambda d:d['archive_v1']['entries'].pop(str(ROOT/'repos'/'ghost'))),
 ('missing-archived',lambda d:d['archive_v1']['entries'].pop(str(ROOT/'repos'/'beta'))),
 ('orphan',lambda d:d['archive_v1']['entries'].update({str(ROOT/'repos'/'orphan'):'orphan'})),
 ('pending',lambda d:d['archive_v1'].update(pending=[{'path':str(ROOT/'repos'/'ghost'),'name':'ghost'}])),
 ('receipt-gen',lambda d:d['archive_v1']['receipts']['A'].update(generation=10)),
 ('receipt-state',lambda d:d['archive_v1']['receipts']['A'].update(state='active')),
 ('receipt-identity',lambda d:d['archive_v1']['receipts']['A'].update(path='/other')),
 ('receipt-empty',lambda d:d['archive_v1']['receipts'].update({'':d['archive_v1']['receipts']['A']}))]
for version in [2,3]:
    extra=[('flag-false',lambda d:d.update(archive_enabled=False)),('retired-false',lambda d:d.update(delete_retired=False))]
    for name,damage in mutations+extra:
        store=new(f'v{version}-{name}',data(ROOT/'repos',version));old=store.load()
        damaged=data(ROOT/'repos',version);damage(damaged);store.path.write_text(json.dumps(damaged))
        for fn in [store.load,store.start,lambda:store.save(replace(old,markdown_theme='dark'))]: refuse(fn,store)

# Legacy guard before upgrade, then complete import and repeat start.
store=new('legacy',{'rootdir':str(ROOT/'repos'),'repos':['ghost','alpha'],'future':{'keep':[1,2]}})
old=store.load();refuse(lambda:store.save(replace(old,repos=('alpha',))),store)
current=store.start();raw=store.path.read_bytes();assert store.start().revision==current.revision and store.path.read_bytes()==raw
refuse(lambda:store.save(replace(old,markdown_theme='dark')),store)
store.save(replace(current,repos=current.repos+('new',)))
assert set(json.loads(store.load().extra_json)['archive_v1']['entries'].values())=={'ghost','alpha','new'}

# History survives restart and stale retries; conflicting IDs cannot mutate.
store=new('history',data(ROOT/'repos',2));before=store.load();current=store.start()
svc=ArchiveService(store);raw=store.path.read_bytes();r=svc.execute(before,'archive',str(ROOT/'repos'/'alpha'),'A')
assert r.replayed and r.state=='archived' and 'alpha' in r.settings.repos and store.path.read_bytes()==raw
refuse(lambda:svc.execute(current,'restore',str(ROOT/'repos'/'alpha'),'A'),store)
svc.execute(current,'archive',str(ROOT/'repos'/'ghost'),'C');svc.execute(store.load(),'restore',str(ROOT/'repos'/'ghost'),'D')
raw=store.path.read_bytes();r=ArchiveService(SettingsStore(store.path)).execute(current,'archive',str(ROOT/'repos'/'ghost'),'C')
assert r.replayed and 'ghost' in r.settings.repos and store.path.read_bytes()==raw
refuse(lambda:store.save(replace(store.load(),repos=('alpha',))),store)
refuse(lambda:store.save(replace(store.load(),repos=store.load().repos+('beta',))),store)

# Real failed os.replace, held flock, stale creation, malformed legacy.
for version in [1,2,3]:
    value={'rootdir':str(ROOT/'repos'),'repos':['alpha']} if version==1 else data(ROOT/'repos',version)
    store=new(f'failure-{version}',value);snap=store.load()
    with patch('vcs_lite.core.settings.os.replace',side_effect=OSError('independent injected failure')):
        refuse(lambda:store.save(replace(snap,repos=snap.repos+('new',))),store)
    assert not list(ROOT.glob('.settings-*.tmp'))
    with store._locked(): refuse(lambda:store.save(replace(snap,markdown_theme='dark')),store)
    store.save(replace(snap,markdown_theme='dark'));refuse(lambda:store.save(replace(snap,list_view='project')),store)

# Actual historical modules: fresh read and stale write against final schema.
for label,ref in [('B1','trial-archive-b1'),('P3','trial-archive-p3')]:
    source=subprocess.check_output(['git','-C',str(REPO),'show',ref+':packages/vcs_lite/src/vcs_lite/core/settings.py'])
    module_path=ROOT/(label+'.py');module_path.write_bytes(source)
    spec=importlib.util.spec_from_file_location('review_'+label,module_path);module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module;spec.loader.exec_module(module)
    store=new('old-'+label,data(ROOT/'repos',2));legacy=module.SettingsStore(store.path);snap=legacy.load();store.start();raw=store.path.read_bytes()
    for fn in [legacy.load,lambda:legacy.save(replace(snap,repos=()))]:
        try:fn()
        except module.SettingsError:pass
        else:raise AssertionError('Old client accepted schema3')
        assert store.path.read_bytes()==raw;count+=1
print(json.dumps({'passed':True,'refusals':count,'fixture':str(ROOT),'replay_and_addition':True,'actual_B1_P3':True}))
