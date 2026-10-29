"""Archive commands and durable receipts for the final watched-entry catalog.

Trace: DES-VCS-090, REQ-VCS-058, DES-VCS-084, REQ-VCS-050, REQ-VCS-051
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

from vcs_lite.core.settings import Settings, SettingsError, SettingsStore, archive_metadata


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
    def _metadata(current: Settings):
        try:
            return archive_metadata(current)
        except (ValueError, TypeError, OSError) as exc:
            raise SettingsError(str(exc)) from exc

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
        known = meta["entries"]
        active = [(str(settings.repo_path(name).resolve()), name) for name in settings.repos]
        archived = [(path, known[path]) for path in settings.archived_repos]
        return active, archived

    def execute(self, expected: Settings, action: str, path: str, command_id: str) -> ArchiveResult:
        if (action not in ('archive', 'restore') or not isinstance(command_id, str) or
                not command_id.strip() or not isinstance(path, str) or
                not Path(path).is_absolute() or str(Path(path).resolve()) != path):
            raise SettingsError('Niepoprawne polecenie. Wskaż znany wpis, akcję i niepuste ID.')
        with self._transaction() as current:
            meta = self._metadata(current)
            known = meta["entries"]
            if path not in known:
                raise SettingsError('Wpis nie należy do tego pliku ustawień; zachowano dane.')
            receipt = meta['receipts'].get(command_id)
            if receipt is not None:
                if (receipt['action'], receipt['path']) != (action, path):
                    raise SettingsError('ID użyte z innym poleceniem. Zachowano dane; dla nowego zamiaru użyj nowego ID.')
                return ArchiveResult(current, receipt['state'], receipt['generation'], replayed=True)
            self._fresh(expected, current)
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
