"""Path completer with real-time suggestion popup."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from textual.suggester import Suggester

if TYPE_CHECKING:
    pass


class PathSuggester(Suggester):
    """Suggester that provides multiple path completions based on filesystem."""

    def __init__(self, case_sensitive: bool = False) -> None:
        super().__init__(use_cache=False, case_sensitive=case_sensitive)

    async def get_suggestion(self, value: str) -> str | None:
        """Get a single suggestion (first match)."""
        suggestions = await self.get_suggestions(value)
        if suggestions:
            return suggestions[0]
        return None

    async def get_suggestions(self, value: str) -> list[str]:
        """Get all matching suggestions for the given path."""
        if not value or not value.strip():
            return []

        value = value.strip()
        try:
            path = Path(value)

            if path.is_absolute():
                parent = path.parent
                prefix = path.name
            elif value.startswith('.'):
                return await self._handle_relative_path(value)
            else:
                return await self._handle_relative_path(value)

        except (OSError, PermissionError, ValueError):
            return []

        return []

    async def _handle_relative_path(self, value: str) -> list[str]:
        """Handle relative paths starting with '.' or plain names."""
        if value.startswith('.'):
            rest = value[1:].lstrip('/\\')
            if not rest:
                return self._list_directory(Path.cwd())
            if '/' in rest or '\\' in rest:
                parts = rest.split('/', 1)
                if '\\' in parts[0]:
                    parts = parts[0].split('\\', 1)
                base = Path.cwd()
                parent = base / parts[0]
                prefix = parts[1] if len(parts) > 1 else ''
            else:
                parent = Path.cwd()
                prefix = rest
        else:
            if '/' in value:
                parts = value.split('/', 1)
                base = Path(parts[0])
                if not base.is_dir():
                    return []
                parent = base
                prefix = parts[1] if len(parts) > 1 else ''
            else:
                parent = Path.cwd()
                prefix = value

        if not parent.is_dir():
            return []

        return self._list_matching(parent, prefix, value)

    def _list_directory(self, directory: Path) -> list[str]:
        """List directory contents formatted for suggestions."""
        try:
            entries = []
            for entry in os.scandir(directory):
                try:
                    if entry.is_dir():
                        entries.append(entry.name + '/')
                    else:
                        entries.append(entry.name)
                except (OSError, PermissionError):
                    continue
            entries.sort(key=lambda x: (not x.endswith('/'), x.lower()))
            return entries[:20]
        except (OSError, PermissionError):
            return []

    def _list_matching(self, parent: Path, prefix: str, full_value: str) -> list[str]:
        """List directory entries matching prefix."""
        try:
            entries = []
            for entry in os.scandir(parent):
                try:
                    if not entry.name.startswith(prefix):
                        continue
                    if entry.is_dir():
                        entries.append(entry.name + '/')
                    else:
                        entries.append(entry.name)
                except (OSError, PermissionError):
                    continue
            entries.sort(key=lambda x: (not x.endswith('/'), x.lower()))
            return entries[:20]
        except (OSError, PermissionError):
            return []