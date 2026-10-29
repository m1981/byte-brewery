"""Which repositories are watched: scanning rootdir and persisting the choice.

Trace: DES-VCS-081, DES-VCS-082, REQ-VCS-047, REQ-VCS-048, REQ-VCS-049, DES-VCS-069, REQ-VCS-036, DES-VCS-019, DES-VCS-049, DEC-VCS-106, REQ-VCS-031, DEC-VCS-091, DES-VCS-020, DES-VCS-037, DES-VCS-045, REQ-VCS-001, REQ-VCS-025, REQ-VCS-017, DEC-VCS-007, DEC-VCS-016, DEC-VCS-027
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

DEFAULT_ROOTDIR = "~/PycharmProjects"
MARKDOWN_THEMES = ("system", "light", "dark")  # the rendered Markdown diff page (REQ-VCS-031)
LIST_VIEWS = ("changes", "folders", "project")  # the View switch (REQ-VCS-025, DEC-VCS-091)


def default_settings_path() -> Path:
    return Path.home() / "Library" / "Application Support" / "vcs-lite" / "settings.json"


class SettingsError(Exception):
    """Settings could not be read or written."""


class RootDirNotFound(SettingsError):
    def __init__(self, rootdir: Path):
        super().__init__(f"Katalog z repozytoriami nie istnieje: {rootdir}")
        self.rootdir = rootdir


@dataclass(frozen=True)
class Settings:
    rootdir: str = DEFAULT_ROOTDIR
    repos: tuple[str, ...] = ()
    external_diff_tool: tuple[str, ...] = ()   # the diff tool plugin, off by default (DEC-VCS-106)
    list_view: str = "changes"
    markdown_theme: str = "system"
    history_height: int = 240                  # the history panel, in points (DES-VCS-069)

    generation: int = field(default=0, compare=False)
    delete_retired: bool = False
    archive_enabled: bool = False
    archived_repos: tuple[str, ...] = ()
    extra_json: str = "{}"                     # immutable representation of extension metadata
    revision: str | None = field(default=None, compare=False, repr=False)

    @property
    def root_path(self) -> Path:
        return Path(self.rootdir).expanduser()

    def repo_path(self, name: str) -> Path:
        return self.root_path / name

    def to_dict(self) -> dict[str, Any]:
        data = json.loads(self.extra_json)
        if not isinstance(data, dict):
            raise ValueError("dodatkowe metadane muszą być obiektem JSON")
        data.update({"rootdir": self.rootdir, "repos": list(self.repos), "list_view": self.list_view,
                     "markdown_theme": self.markdown_theme, "history_height": self.history_height,
                     "schema_version": 2, "generation": self.generation,
                     "delete_retired": self.delete_retired, "archive_enabled": self.archive_enabled,
                     "archived_repos": list(self.archived_repos)})
        if self.external_diff_tool:
            data["external_diff_tool"] = list(self.external_diff_tool)
        return data

    @classmethod
    def from_dict(cls, data: Any) -> Settings:
        """Missing keys take defaults; values of the wrong type raise ValueError. The old key "diff_tool"
        (Beyond Compare) is not read, so it cannot bring the removed tool back (DEC-VCS-106)."""
        if not isinstance(data, dict):
            raise ValueError("oczekiwano obiektu JSON")
        version = data.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            raise ValueError("nieobsługiwany schema_version; użyj zgodnego wydania, nie zapisuj tego pliku")
        archive_keys = {"generation", "delete_retired", "archive_enabled", "archived_repos"}
        if version == 2 and not (archive_keys | {"rootdir", "repos"}).issubset(data):
            raise ValueError("niekompletny schemat 2: brak wymaganych pól")
        if version == 1 and archive_keys.intersection(data):
            raise ValueError("metadane archiwum wymagają schematu 2")
        generation = data.get("generation", 0)
        if type(generation) is not int or generation < 0:
            raise ValueError("generation musi być nieujemną liczbą całkowitą")
        retired, enabled = data.get("delete_retired", False), data.get("archive_enabled", False)
        if type(retired) is not bool or type(enabled) is not bool:
            raise ValueError("delete_retired i archive_enabled muszą być bool")
        archived = _strings(data, "archived_repos", ())
        if len(set(archived)) != len(archived) or any(not Path(p).is_absolute() or str(Path(p).resolve()) != p for p in archived):
            raise ValueError("archived_repos wymaga unikalnych, znormalizowanych pełnych ścieżek")
        if archived and not retired:
            raise ValueError("archiwum wymaga trwałej polityki delete_retired")
        defaults = cls()
        rootdir = data.get("rootdir", defaults.rootdir)
        if not isinstance(rootdir, str):
            raise ValueError("„rootdir” musi być tekstem")
        show_folders = data.get("show_folders", False)  # before the View switch (DEC-VCS-091)
        if not isinstance(show_folders, bool):
            raise ValueError("„show_folders” musi być wartością true albo false")
        list_view = data.get("list_view", "folders" if show_folders else defaults.list_view)
        if list_view not in LIST_VIEWS:
            raise ValueError(f"„list_view” musi być jedną z wartości: {', '.join(LIST_VIEWS)}")
        markdown_theme = data.get("markdown_theme", defaults.markdown_theme)
        if markdown_theme not in MARKDOWN_THEMES:
            raise ValueError(f"„markdown_theme” musi być jedną z wartości: {', '.join(MARKDOWN_THEMES)}")
        history_height = data.get("history_height", defaults.history_height)
        if not isinstance(history_height, int) or isinstance(history_height, bool):
            raise ValueError("„history_height” musi być liczbą całkowitą")
        repos = _strings(data, "repos", defaults.repos)
        if len(set(repos)) != len(repos) or any(not n or n in (".", "..") or Path(n).name != n for n in repos):
            raise ValueError("repos wymaga unikalnych nazw pierwszego poziomu")
        if {str((Path(rootdir).expanduser() / n).resolve()) for n in repos}.intersection(archived):
            raise ValueError("wpis archiwalny nie może być aktywny; użyj przywracania archiwum")
        known = {"schema_version", "rootdir", "repos", "external_diff_tool", "list_view", "markdown_theme",
                 "history_height", "diff_tool", "show_folders"} | archive_keys
        extra_json = json.dumps({k: v for k, v in data.items() if k not in known}, sort_keys=True, allow_nan=False)
        return cls(
            rootdir=rootdir,
            repos=repos,
            generation=generation, delete_retired=retired, archive_enabled=enabled,
            archived_repos=archived, extra_json=extra_json,
            external_diff_tool=_strings(data, "external_diff_tool", defaults.external_diff_tool),
            list_view=list_view,
            markdown_theme=markdown_theme,
            history_height=history_height,
        )


def _strings(data: dict[str, Any], key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    value = data.get(key, list(default))
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"„{key}” musi być listą tekstów")
    return tuple(value)


def _is_repository(folder: Path) -> bool:
    return (folder / ".git").exists()  # a directory, or a file in a linked worktree


def scan_rootdir(rootdir: Path) -> list[str]:
    """Names of first-level, non-hidden folders of rootdir that are git repositories."""
    if not rootdir.is_dir():
        raise RootDirNotFound(rootdir)
    return sorted(
        entry.name
        for entry in rootdir.iterdir()
        if entry.is_dir() and not entry.name.startswith(".") and _is_repository(entry)
    )


def guard_legacy_choice(current: Settings, candidate: Settings) -> None:
    """Guard in both model and persistence: stale requests are checked again under the file lock."""
    if current.delete_retired:
        if current.root_path.resolve() != candidate.root_path.resolve() or not set(current.repos).issubset(candidate.repos):
            raise SettingsError("Zapominanie wpisów jest wycofane. Użyj archiwizacji w zgodnym wydaniu; zachowano dane.")
    if {str(candidate.repo_path(n).resolve()) for n in candidate.repos}.intersection(current.archived_repos):
        raise SettingsError("Wpis jest w archiwum. Użyj przywracania w zgodnym wydaniu; zachowano dane.")


class SettingsStore:
    def __init__(self, path: Path):
        self.path = path.expanduser().resolve()

    def _revision(self, raw: bytes) -> str:
        return hashlib.sha256(os.fsencode(self.path) + b"\0" + raw).hexdigest()

    def load(self) -> Settings:
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return Settings()
        except OSError as exc:
            raise SettingsError(f"Nie można odczytać ustawień {self.path}: {exc}") from exc
        try:
            settings = Settings.from_dict(json.loads(raw))
            return replace(settings, revision=self._revision(raw))
        except (ValueError, TypeError, OSError) as exc:
            raise SettingsError(f"Nie można odczytać ustawień {self.path}: {exc}") from exc

    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path) + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise SettingsError("Ustawienia są zajęte przez inną instancję. Ponów po zakończeniu jej zapisu.") from exc
            yield
        finally:
            # Closing releases flock; never unlink the lock inode or report a false failure after commit.
            with suppress(OSError):
                os.close(fd)

    def save(self, settings: Settings) -> Settings:
        """Commit preferences from a loaded snapshot; a stale revision is never silently merged."""
        return self._commit(settings)

    def activate_archive_policy(self, expected: Settings) -> Settings:
        return self._commit(replace(expected, delete_retired=True), control="activate")

    def disable_archive_exposure(self, expected: Settings) -> Settings:
        return self._commit(replace(expected, archive_enabled=False), control="disable")

    def _commit(self, settings: Settings, *, control: str | None = None) -> Settings:
        try:
            with self._locked():
                current = self.load()
                if settings.revision != current.revision:
                    raise SettingsError("Ustawienia zmieniły się od odczytu. Otwórz aplikację ponownie, aby odczytać bieżący stan; nie zapisano zmiany.")
                candidate = replace(Settings.from_dict(settings.to_dict()), revision=settings.revision)
                if current.revision is not None:
                    guard_legacy_choice(current, candidate)
                    protected = ["archived_repos", "extra_json", "generation"]
                    if control != "activate":
                        protected.append("delete_retired")
                    if control != "disable":
                        protected.append("archive_enabled")
                    if any(getattr(current, key) != getattr(candidate, key) for key in protected):
                        raise SettingsError("Zwykły zapis nie zmienia metadanych archiwum ani polityki. Użyj właściwej operacji zgodnego wydania.")
                return self._write_snapshot(current, candidate)
        except (OSError, ValueError, TypeError) as exc:
            raise SettingsError(f"Nie można zapisać ustawień {self.path}: {exc}") from exc

    def _write_snapshot(self, current: Settings, candidate: Settings) -> Settings:
        """Internal publisher; caller holds _locked and has checked the operation's contract."""
        candidate = replace(Settings.from_dict(candidate.to_dict()), generation=current.generation + 1)
        payload = json.dumps(candidate.to_dict(), ensure_ascii=False, indent=2, allow_nan=False)
        result = replace(candidate, revision=self._revision(payload.encode("utf-8")))
        self._write_atomically(payload)
        return result

    def _write_atomically(self, payload: str) -> None:
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".settings-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            with suppress(OSError):
                Path(tmp).unlink(missing_ok=True)
            raise
