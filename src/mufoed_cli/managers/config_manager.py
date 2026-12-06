"""Configuration management."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

from mufoed_cli.managers import paths
from mufoed_cli.managers.atomic_write import atomic_write_text

RECENT_FILES_LIMIT = 20
AUTOSAVE_MIN_SECONDS = 2


class SessionFile(TypedDict):
    """One tab of a saved session; ``cursor`` is ``[row, column]`` for text files."""

    path: str
    cursor: list[int] | None


class Session(TypedDict):
    """The tabs open in a root folder when the app quit."""

    files: list[SessionFile]
    active: int


def _valid_session(raw: object) -> Session | None:
    """``raw`` as a session, dropping malformed tabs; None if it is not one."""
    if not isinstance(raw, dict) or not isinstance(raw.get("files"), list):
        return None
    files: list[SessionFile] = []
    for entry in raw["files"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            continue
        cursor = entry.get("cursor")
        valid: list[int] | None = None
        if isinstance(cursor, list) and len(cursor) == 2:
            numbers = [n for n in cursor if isinstance(n, int) and not isinstance(n, bool)]
            if len(numbers) == 2 and min(numbers) >= 0:
                valid = numbers
        files.append({"path": entry["path"], "cursor": valid})
    active = raw.get("active")
    if not isinstance(active, int) or isinstance(active, bool) or not 0 <= active < len(files):
        active = 0
    return {"files": files, "active": active}


Patch = Callable[[dict], None]
"""A change to one setting, applied to a loaded configuration dict in place."""


def _default_config() -> dict:
    return {
        "csv": {"delimiter": ",", "column_widths": {}},
        "sidebar_width": 24,
        "sessions": {},
        "recent_files": [],
        "keybindings": {},
        "autosave_seconds": 0,
    }


class ConfigManager:
    """Manages application configuration (CSV delimiter, etc.).

    Several instances (one per folder the app was launched in) share ``config.json``,
    so every save re-reads the file and changes only its own setting.
    """

    def __init__(self, config_path: Path | None = None):
        """Initialize the config manager.

        Args:
            config_path: Path to config file (defaults to ``config.json`` in the
                user's configuration folder, see ``managers/paths.py``)
        """
        self._config_path = config_path or paths.config_file()
        self._config = self._load_config()

    @property
    def csv_delimiter(self) -> str:
        """Get the configured CSV delimiter."""
        return self._config["csv"]["delimiter"]

    @csv_delimiter.setter
    def csv_delimiter(self, value: str) -> None:
        """Set the CSV delimiter and save config.

        Args:
            value: New delimiter character
        """

        def patch(config: dict) -> None:
            config["csv"]["delimiter"] = value

        self._save_config(patch)

    @property
    def column_widths(self) -> dict[str, list[int]]:
        """Get stored column widths keyed by file path."""
        return self._config["csv"].get("column_widths", {})

    def set_column_widths(self, file_path: str, widths: list[int]) -> None:
        """Store column widths for a file."""

        def patch(config: dict) -> None:
            config["csv"].setdefault("column_widths", {})[file_path] = widths

        self._save_config(patch)

    @property
    def sidebar_width(self) -> int:
        """Get the configured sidebar width."""
        return self._config.get("sidebar_width", 24)

    @sidebar_width.setter
    def sidebar_width(self, value: int) -> None:
        """Set the sidebar width and save config."""
        width = max(12, min(value, 60))

        def patch(config: dict) -> None:
            config["sidebar_width"] = width

        self._save_config(patch)

    def session_for(self, root: Path) -> Session | None:
        """The session saved for ``root``, if any."""
        return self._config["sessions"].get(str(root))

    def set_session(self, root: Path, files: list[SessionFile], active: int) -> None:
        """Remember the tabs of ``root`` (``active`` is an index into ``files``)."""
        session = _valid_session({"files": files, "active": active})
        if session is None:
            return

        def patch(config: dict) -> None:
            config["sessions"][str(root)] = session

        self._save_config(patch)

    @property
    def autosave_seconds(self) -> int:
        """Autosave interval in seconds (0: off; positive values are at least 2)."""
        return self._config["autosave_seconds"]

    @property
    def keybindings(self) -> dict[str, str]:
        """``keybindings``: binding id -> key (or comma-separated keys), as written."""
        return dict(self._config["keybindings"])

    @property
    def recent_files(self) -> list[str]:
        """Recently opened files, most recent first."""
        return list(self._config["recent_files"])

    def add_recent_file(self, path: Path) -> None:
        """Move ``path`` to the front of the recent files (at most ``RECENT_FILES_LIMIT``)."""
        entry = str(path)

        def patch(config: dict) -> None:
            recent = [p for p in config["recent_files"] if p != entry]
            config["recent_files"] = [entry, *recent][:RECENT_FILES_LIMIT]

        self._save_config(patch)

    def _load_config(self) -> dict:
        """Load configuration from disk (defaults when missing or invalid)."""
        return self._read_disk() or _default_config()

    def _read_disk(self) -> dict | None:
        """The validated configuration on disk; None if missing, unreadable or not an object."""
        try:
            raw = json.loads(self._config_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(raw, dict):
            return None
        result = _default_config()
        csv_section = raw.get("csv")
        if isinstance(csv_section, dict):
            configured = csv_section.get("delimiter")
            if isinstance(configured, str) and len(configured) == 1:
                result["csv"]["delimiter"] = configured
            stored_widths = csv_section.get("column_widths")
            if isinstance(stored_widths, dict):
                result["csv"]["column_widths"] = {
                    k: v
                    for k, v in stored_widths.items()
                    if isinstance(v, list) and all(isinstance(w, int) for w in v)
                }
        sessions = raw.get("sessions")
        if isinstance(sessions, dict):
            result["sessions"] = {
                root: session
                for root, value in sessions.items()
                if isinstance(root, str) and (session := _valid_session(value)) is not None
            }
        recent = raw.get("recent_files")
        if isinstance(recent, list):
            result["recent_files"] = [p for p in recent if isinstance(p, str)][:RECENT_FILES_LIMIT]
        autosave = raw.get("autosave_seconds")
        if isinstance(autosave, int) and not isinstance(autosave, bool) and autosave > 0:
            result["autosave_seconds"] = max(AUTOSAVE_MIN_SECONDS, autosave)
        keybindings = raw.get("keybindings")
        if isinstance(keybindings, dict):
            result["keybindings"] = {
                name: keys
                for name, keys in keybindings.items()
                if isinstance(name, str) and isinstance(keys, str) and keys.strip()
            }
        stored_sidebar = raw.get("sidebar_width")
        if isinstance(stored_sidebar, int):
            result["sidebar_width"] = max(12, min(stored_sidebar, 60))
        return result

    def _save_config(self, patch: Patch) -> bool:
        """Apply ``patch`` in memory and to the file as it is on disk now, then write it.

        Re-reading first keeps what other instances saved since this one started (their
        sessions, recent files, settings). If the file is missing or invalid, the
        in-memory configuration is written instead.

        Returns:
            True if successful, False otherwise
        """
        patch(self._config)
        on_disk = self._read_disk()
        if on_disk is not None:
            patch(on_disk)
            self._config = on_disk
        try:
            paths.ensure_parent(self._config_path)
            atomic_write_text(self._config_path, json.dumps(self._config, indent=2))
            return True
        except OSError:
            return False
