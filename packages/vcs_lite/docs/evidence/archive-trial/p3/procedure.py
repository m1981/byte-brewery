"""P3 fixture-only procedure; no production entry point. Trace: DES-VCS-087, DES-VCS-088."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from dataclasses import replace

from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore, SettingsError
from vcs_lite.ui.notes import NoteStore

COHORTS = ('pilot', 'control')
KINDS = ('legacy', 'lost_ack', 'retry_after_restore', 'stale_new')
PACKAGE = Path(__file__).resolve().parents[4]


def write_json(path, value):
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)+'\n'
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.p3-')
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_identity():
    paths = list((PACKAGE/'src').rglob('*.py')) + list((PACKAGE/'tests').rglob('*.py'))
    paths += list(Path(__file__).parent.glob('*.py')) + [PACKAGE/'pyproject.toml']
    return {str(p.relative_to(PACKAGE)): digest(p) for p in sorted(paths)}


def create_fixture(folder):
    """Never reuse the user's P2 demo or any existing destination."""
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    root = folder/'repos'
    root.mkdir()
    for name in ('alpha', 'beta'):
        (root/name).mkdir()
        (root/name/'README.txt').write_text('P3 isolated fixture\n')
    for name in COHORTS:
        store = SettingsStore(folder/name/'settings.json')
        store.save(replace(store.load(), rootdir=str(root), repos=('alpha', 'beta', 'ghost')))
        service = ArchiveService(store)
        service.prepare(store.load())
        service.migrate_batch(store.load(), 1)
        service.enable(store.load())
        stale = store.load()
        service.execute(store.load(), 'archive', str(root/'beta'), 'lost-beta')
        service.execute(store.load(), 'archive', str(root/'alpha'), 'archive-alpha')
        service.execute(store.load(), 'restore', str(root/'alpha'), 'restore-alpha')
        if name == 'control':
            store.disable_archive_exposure(store.load())
        # Simulate B1 adding a new entry outside the original queue.
        store.save(replace(store.load(), repos=store.load().repos+('new-from-b1',)))
        NoteStore(store.path.parent/'notes').write(root/'alpha', 'Notatka P3 — zachowaj.\n')
        intents = {
            'legacy': {'revision': stale.revision, 'resolution': None},
            'lost_ack': {'id': 'lost-beta', 'action': 'archive', 'path': str(root/'beta'), 'resolution': None},
            'retry_after_restore': {'id': 'archive-alpha', 'action': 'archive', 'path': str(root/'alpha'), 'resolution': None},
            'stale_new': {'id': 'new-ghost', 'action': 'archive', 'path': str(root/'ghost'),
                          'revision': stale.revision, 'resolution': None},
        }
        write_json(store.path.parent/'intents.json', intents)
    return {name: folder/name/'settings.json' for name in COHORTS}



def read_intents(path):
    """Validate the fixture journal before using it as commands or evidence."""
    intents = json.loads(path.read_text())
    if not isinstance(intents, dict) or set(intents) != set(KINDS):
        raise ValueError('Unexpected known-intent inventory')
    resolutions = dict(zip(KINDS, ('refused', 'replayed', 'replayed_active', 'refused_then_refreshed')))
    for kind, item in intents.items():
        if not isinstance(item, dict) or 'resolution' not in item:
            raise ValueError('Invalid known-intent record: '+kind)
        if item['resolution'] not in (None, resolutions[kind]):
            raise ValueError('Invalid known-intent resolution: '+kind)
        fields = ['revision'] if kind == 'legacy' else ['id', 'action', 'path']
        if kind == 'stale_new':
            fields.append('revision')
        for field in fields:
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError('Missing/invalid known-intent field: '+kind+'.'+field)
        if kind == 'stale_new' and item['resolution'] is not None:
            decision = item.get('refresh_decision')
            if not isinstance(decision, str) or not decision.strip():
                raise ValueError('Resolved intent without recorded refresh decision')
    return intents


def inspect_cohort(path):
    path = Path(path).resolve()
    result = {'path': str(path), 'ready': False}
    try:
        if not path.is_file():
            raise ValueError('Missing cohort settings')
        store = SettingsStore(path)
        current = store.load()
        service = ArchiveService(store)
        active, archived = service.rows(current)  # validate identities and receipt structure
        meta = json.loads(current.extra_json)['archive_v1']
        intents_path = path.parent/'intents.json'
        intents = read_intents(intents_path)
        result.update(schema=json.loads(path.read_text())['schema_version'], generation=current.generation,
                      revision=current.revision, sha256=digest(path),
                      enabled=current.archive_enabled, retired=current.delete_retired,
                      active=[list(row) for row in active], archived=[list(row) for row in archived], entries=meta['entries'], pending=meta['pending'],
                      intents=intents, intents_sha256=digest(intents_path),
                      notes={str(p.relative_to(path.parent)): digest(p)
                             for p in sorted((path.parent/'notes').glob('*')) if p.is_file()})
        errors = []
        if not current.archive_enabled or not current.delete_retired:
            errors.append('Exposure/policy not enabled')
        if meta['pending'] or meta['entries'] != dict(active+archived):
            errors.append('Incomplete identity catalog/progress')
        expected = dict(zip(KINDS, ('refused', 'replayed', 'replayed_active', 'refused_then_refreshed')))
        if set(intents) != set(KINDS):
            errors.append('Missing/unexpected known intent')
        for kind, resolution in expected.items():
            item = intents.get(kind, {})
            if item.get('resolution') != resolution:
                errors.append('Unresolved known intent: '+kind)
            if kind != 'legacy':
                receipt = meta['receipts'].get(item.get('id'), {})
                if not receipt or (receipt.get('action'), receipt.get('path')) != (item.get('action'), item.get('path')):
                    errors.append('Missing/mismatched receipt: '+kind)
        result.update(ready=not errors, errors=errors)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, SettingsError) as exc:
        result['errors'] = [str(exc)]
    return result


def assess(cohorts):
    """Read-only snapshot, valid only while all other writers are stopped."""
    states = {name: inspect_cohort(cohorts[name]) if name in cohorts else
              {'ready': False, 'errors': ['Missing cohort binding']} for name in COHORTS}
    paths = [str(Path(path).resolve()) for path in cohorts.values()]
    bindings_ok = set(cohorts) == set(COHORTS) and len(set(paths)) == len(COHORTS)
    return {'ready': bindings_ok and all(s['ready'] for s in states.values()),
            'bindings_ok': bindings_ok, 'cohorts': states, 'code': code_identity(),
            'scope': 'isolated P3 snapshot; external writers must be stopped; no user acceptance'}


def applicable(report, cohorts):
    current = assess(cohorts)
    return report.get('ready') is True and current['ready'] and report == current


def expect_refusal(operation, store):
    before = store.path.read_bytes()
    try:
        operation()
    except SettingsError as exc:
        if store.path.read_bytes() != before:
            raise AssertionError('Refusal changed settings')
        return str(exc)
    raise AssertionError('Expected refusal did not occur')


def settle(path):
    """Reconcile only the four known fixture intents. Repeat is receipt-safe."""
    store = SettingsStore(path)
    service = ArchiveService(store)
    target = path.parent/'intents.json'
    intents = read_intents(target)
    # Do not rerun a resolved historical schedule against a newer snapshot.
    for kind in KINDS:
        item = intents[kind]
        if item['resolution'] is not None:
            continue
        current = store.load()
        if kind == 'legacy':
            delayed = expect_refusal(lambda: store.save(replace(current, revision=item['revision'], repos=())), store)
            message = expect_refusal(lambda: store.save(replace(current, repos=())), store)
            item.update(resolution='refused', reason=message, delayed_reason=delayed)
        elif kind in ('lost_ack', 'retry_after_restore'):
            before = store.path.read_bytes()
            result = service.execute(current, item['action'], item['path'], item['id'])
            assert result.replayed and result.state == 'archived'
            assert before == store.path.read_bytes()
            if kind == 'retry_after_restore':
                assert 'alpha' in result.settings.repos
                item['resolution'] = 'replayed_active'
            else:
                assert item['path'] in result.settings.archived_repos
                item['resolution'] = 'replayed'
            item.update(receipt_generation=result.generation, current_generation=result.settings.generation)
        else:
            # A crash after the command commit but before this journal write can replay its receipt.
            meta = json.loads(current.extra_json)['archive_v1']
            if item['id'] not in meta['receipts']:
                stale = replace(current, revision=item['revision'])
                message = expect_refusal(lambda: service.execute(stale, item['action'], item['path'], item['id']), store)
                item['reason'] = message
                item['refresh_decision'] = 'Fixture operator explicitly re-read and confirmed archive ghost'
                write_json(target, intents)
            elif not item.get('refresh_decision'):
                raise ValueError('Receipt without recorded refresh decision')
            result = service.execute(store.load(), item['action'], item['path'], item['id'])
            item.update(resolution='refused_then_refreshed', receipt_generation=result.generation)
        write_json(target, intents)


def switch(cohorts, before_cohort=None):
    """Sequential commits, never a cross-file transaction. Preserve partial status on failure."""
    failures = {}
    if set(cohorts) != set(COHORTS) or len({str(Path(p).resolve()) for p in cohorts.values()}) != 2:
        return assess(cohorts)
    for name in COHORTS:
        try:
            if before_cohort:
                before_cohort(name)
            path = Path(cohorts[name])
            if not path.is_file():
                raise ValueError('Missing cohort settings')
            service = ArchiveService(SettingsStore(path))
            # Always call at least once: B1 can add an entry after pending becomes empty.
            while True:
                current = service.migrate_batch(service.load(), 1)
                if not json.loads(current.extra_json)['archive_v1']['pending']:
                    break
            service.enable(service.load())
            settle(path)
        except (OSError, ValueError, SettingsError, AssertionError) as exc:
            failures[name] = str(exc)
            break
    report = assess(cohorts)
    if failures:
        report.update(ready=False, failures=failures)
    return report
