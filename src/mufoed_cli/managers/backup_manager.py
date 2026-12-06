"""Backups of unsaved text, so a crash or a killed terminal does not lose it (no Textual)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from mufoed_cli.managers import paths
from mufoed_cli.managers.atomic_write import atomic_write_text

BACKUP_FOLDER = paths.BACKUP_DIR_NAME
"""Name of the backups folder inside the user's configuration folder (``paths.backup_dir()``)."""


@dataclass(frozen=True)
class Backup:
    """The unsaved text of one document, written by process ``pid``."""

    key: str
    path: Path | None
    name: str
    text: str
    pid: int
    file: Path


def pid_alive(pid: int) -> bool:
    """Whether a process with ``pid`` exists (signal 0 only checks)."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # It exists, it is just not ours.
    except OSError:
        return False
    return True


class BackupManager:
    """Writes this process's backups and finds the ones of processes that are gone."""

    def __init__(self, folder: Path | None = None, *, pid: int | None = None) -> None:
        self.folder = Path(folder) if folder is not None else paths.backup_dir()
        self.pid = os.getpid() if pid is None else pid

    def _file(self, key: str) -> Path:
        return self.folder / f"{self.pid}-{key}.json"

    def write(self, key: str, path: Path | None, name: str, text: str) -> None:
        """Write (or replace) the backup of ``key``.

        Raises:
            OSError: If the folder or the file cannot be written.
        """
        self.folder.mkdir(parents=True, exist_ok=True)
        payload = {
            "path": str(path) if path is not None else None,
            "name": name,
            "text": text,
            "pid": self.pid,
        }
        atomic_write_text(self._file(key), json.dumps(payload, ensure_ascii=False))

    def remove(self, key: str) -> None:
        self._file(key).unlink(missing_ok=True)

    def clear(self) -> None:
        """Remove every backup of this process."""
        for backup in self._read_all():
            if backup.pid == self.pid:
                backup.file.unlink(missing_ok=True)

    def orphans(self) -> list[Backup]:
        """Backups of other processes that are no longer running."""
        return [b for b in self._read_all() if b.pid != self.pid and not pid_alive(b.pid)]

    @staticmethod
    def discard(backups: list[Backup]) -> None:
        for backup in backups:
            backup.file.unlink(missing_ok=True)

    def _read_all(self) -> list[Backup]:
        if not self.folder.is_dir():
            return []
        backups: list[Backup] = []
        for file in sorted(self.folder.glob("*.json")):
            backup = self._read(file)
            if backup is not None:
                backups.append(backup)
        return backups

    @staticmethod
    def _read(file: Path) -> Backup | None:
        """A backup file's content, or None if it is unreadable or malformed."""
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        path, name = data.get("path"), data.get("name")
        text, pid = data.get("text"), data.get("pid")
        if not isinstance(name, str) or not isinstance(text, str):
            return None
        if not isinstance(pid, int) or isinstance(pid, bool):
            return None
        if path is not None and not isinstance(path, str):
            return None
        key = file.stem.split("-", 1)[-1]
        return Backup(key, Path(path) if path else None, name, text, pid, file)
