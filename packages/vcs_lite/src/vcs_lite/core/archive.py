"""Bounded archive commands and resumable identity catalog for watched entries.

Trace: DES-VCS-084, DES-VCS-085, REQ-VCS-050, REQ-VCS-051, REQ-VCS-052
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

from vcs_lite.core.settings import Settings, SettingsError, SettingsStore


@dataclass(frozen=True)
class ArchiveResult:
    settings: Settings
    state: str
    generation: int
    replayed: bool = False


class ArchiveService:
    """Every mutation uses the same lock/CAS/atomic publisher as B1 preferences."""

    def __init__(self, store: SettingsStore):
        self.store = store

    @contextmanager
    def _transaction(self):
        try:
            with self.store._locked():
                current = self.store.load()
                if current.revision is None:
                    raise SettingsError('Brak konfiguracji próby. Przygotuj jawny plik ustawień.')
                yield current
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            raise SettingsError(f'Nie wykonano operacji archiwum: {exc}') from exc

    @staticmethod
    def _fresh(expected: Settings, current: Settings):
        if expected.revision != current.revision:
            raise SettingsError('Ustawienia zmieniły się. Użyj „Odśwież”, sprawdź stan i ponów zamiar.')

    @staticmethod
    def _identity(current: Settings, path, name):
        if (not isinstance(path, str) or not isinstance(name, str) or not name or
                name in ('.', '..') or Path(name).name != name or
                not Path(path).is_absolute() or str(Path(path).resolve()) != path or
                str(current.repo_path(name).resolve()) != path):
            raise SettingsError('Niezgodna tożsamość wpisu lub zmieniony alias. Zachowano dane; sprawdź konfigurację.')

    def _metadata(self, current: Settings, *, required=True):
        meta = json.loads(current.extra_json).get('archive_v1')
        if meta is None and 'archive_v1' not in json.loads(current.extra_json):
            if required:
                raise SettingsError('Archiwum nieprzygotowane. Przygotuj migrację na kopii danych.')
            return None
        if (not isinstance(meta, dict) or set(meta) != {'version', 'root', 'entries', 'pending', 'receipts'} or
                type(meta['version']) is not int or meta['version'] != 1 or
                meta['root'] != str(current.root_path.resolve()) or not current.delete_retired or
                not isinstance(meta['entries'], dict) or not isinstance(meta['pending'], list) or
                not isinstance(meta['receipts'], dict)):
            raise SettingsError('Nieobsługiwane lub uszkodzone metadane archiwum. Użyj zgodnego wydania; zachowano dane.')
        identities = {}
        for path, name in meta['entries'].items():
            self._identity(current, path, name)
            identities[path] = name
        pending_paths = set()
        for item in meta['pending']:
            if not isinstance(item, dict) or set(item) != {'path', 'name'}:
                raise SettingsError('Uszkodzona kolejka migracji; zachowano dane.')
            path, name = item['path'], item['name']
            self._identity(current, path, name)
            if path in pending_paths or (path in identities and identities[path] != name):
                raise SettingsError('Powtórzona lub niezgodna tożsamość migracji.')
            pending_paths.add(path)
            identities[path] = name
        for command_id, receipt in meta['receipts'].items():
            if (not isinstance(command_id, str) or not command_id.strip() or not isinstance(receipt, dict) or
                    set(receipt) != {'action', 'path', 'state', 'generation'} or
                    receipt['action'] not in ('archive', 'restore') or
                    not isinstance(receipt['path'], str) or receipt['path'] not in meta['entries'] or
                    receipt['state'] != ('archived' if receipt['action'] == 'archive' else 'active') or
                    type(receipt['generation']) is not int or not 0 < receipt['generation'] <= current.generation):
                raise SettingsError('Uszkodzone potwierdzenie polecenia; zachowano dane.')
        # A B1 writer may add a name, but may not silently rebind a catalogued identity.
        self._known(current, meta)
        return meta

    def _known(self, current, meta):
        known = {}
        names = {}
        stored = dict(meta['entries']) if meta else {}
        if meta:
            stored.update({item['path']: item['name'] for item in meta['pending']})
        for name in current.repos:
            path = str(current.repo_path(name).resolve())
            if path in known:
                raise SettingsError('Dwa wpisy wskazują to samo repozytorium. Uporządkuj aliasy przed migracją.')
            known[path] = name
        for path in current.archived_repos:
            known[path] = stored.get(path, Path(path).name)
        for path, name in {**stored, **known}.items():
            self._identity(current, path, name)
            if name in names and names[name] != path:
                raise SettingsError('Nazwa wskazuje inną tożsamość; zachowano dane.')
            if path in stored and path in known and stored[path] != known[path]:
                raise SettingsError('Alias wpisu zmienił nazwę; zachowano dane.')
            names[name] = path
        if set(stored) - set(known):
            raise SettingsError('Katalog zawiera wpis poza bieżącym zakresem; zachowano dane.')
        return known

    def _save(self, current, meta, **changes):
        extra = json.loads(current.extra_json)
        extra['archive_v1'] = meta
        candidate = replace(current, extra_json=json.dumps(extra, sort_keys=True, allow_nan=False), **changes)
        return self.store._write_snapshot(current, candidate)

    def load(self) -> Settings:
        current = self.store.load()
        self._metadata(current)
        return current

    def rows(self, settings: Settings):
        meta = self._metadata(settings)
        known = self._known(settings, meta)
        active = [(str(settings.repo_path(name).resolve()), name) for name in settings.repos]
        archived = [(path, known[path]) for path in settings.archived_repos]
        return active, archived

    def prepare(self, expected: Settings) -> Settings:
        with self._transaction() as current:
            self._fresh(expected, current)
            if self._metadata(current, required=False) is not None:
                return current
            known = self._known(current, None)
            meta = {'version': 1, 'root': str(current.root_path.resolve()), 'entries': {},
                    'pending': [{'path': path, 'name': name} for path, name in known.items()], 'receipts': {}}
            return self._save(current, meta, delete_retired=True, archive_enabled=False)

    def migrate_batch(self, expected: Settings, limit: int) -> Settings:
        if type(limit) is not int or limit <= 0:
            raise SettingsError('Rozmiar partii musi być dodatnią liczbą całkowitą.')
        with self._transaction() as current:
            self._fresh(expected, current)
            meta = self._metadata(current)
            original = json.dumps(meta, sort_keys=True)
            pending = {item['path']: item['name'] for item in meta['pending']}
            for path, name in self._known(current, meta).items():
                if path not in meta['entries']:
                    pending.setdefault(path, name)
            items = list(pending.items())
            for path, name in items[:limit]:
                meta['entries'].setdefault(path, name)
            meta['pending'] = [{'path': path, 'name': name} for path, name in items[limit:]]
            if json.dumps(meta, sort_keys=True) == original:
                return current
            return self._save(current, meta)

    def enable(self, expected: Settings) -> Settings:
        with self._transaction() as current:
            self._fresh(expected, current)
            meta = self._metadata(current)
            if current.archive_enabled:
                return current
            return self._save(current, meta, archive_enabled=True)

    def execute(self, expected: Settings, action: str, path: str, command_id: str) -> ArchiveResult:
        if (action not in ('archive', 'restore') or not isinstance(command_id, str) or
                not command_id.strip() or not isinstance(path, str) or
                not Path(path).is_absolute() or str(Path(path).resolve()) != path):
            raise SettingsError('Niepoprawne polecenie. Wskaż znany wpis, akcję i niepuste ID.')
        with self._transaction() as current:
            meta = self._metadata(current)
            known = self._known(current, meta)
            if path not in known:
                raise SettingsError('Wpis nie należy do tego pliku ustawień; zachowano dane.')
            receipt = meta['receipts'].get(command_id)
            if receipt is not None:
                if (receipt['action'], receipt['path']) != (action, path):
                    raise SettingsError('ID użyte z innym poleceniem. Zachowano dane; dla nowego zamiaru użyj nowego ID.')
                return ArchiveResult(current, receipt['state'], receipt['generation'], replayed=True)
            self._fresh(expected, current)
            if not current.archive_enabled:
                raise SettingsError('Archiwizacja jest wyłączona dla tej konfiguracji. Odśwież stan; zachowano dane.')
            name = known[path]
            repos, archived = list(current.repos), list(current.archived_repos)
            state = 'archived' if action == 'archive' else 'active'
            if action == 'archive':
                if name in repos: repos.remove(name)
                if path not in archived: archived.append(path)
            else:
                if path in archived: archived.remove(path)
                if name not in repos: repos.append(name)
            meta['entries'].setdefault(path, name)
            meta['receipts'][command_id] = {'action': action, 'path': path, 'state': state,
                                             'generation': current.generation + 1}
            saved = self._save(current, meta, repos=tuple(repos), archived_repos=tuple(archived))
            return ArchiveResult(saved, state, saved.generation)
