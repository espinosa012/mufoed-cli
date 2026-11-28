"""Theme loader: merges the theme layers and keeps every scope apart."""

from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style

from .aliases import SCOPE_ALIASES
from .defaults import DEFAULT_THEME, THEME_SCOPES
from .parser import StyleParser, is_color

USER_THEME_FILENAME = "theme.json"
"""The user's theme, looked up in the working directory (next to ``config.json``)."""

ThemeValue = Style | list[str]
ScopedTheme = dict[str, dict[str, ThemeValue]]


class ThemeLoader:
    """Loads the theme as three layers, each merged token by token over the previous one.

    1. ``DEFAULT_THEME`` (built in).
    2. The packaged ``theme.json``, or ``theme_path`` when given.
    3. The user's ``theme.json`` in the working directory, or ``user_theme_path``.

    A layer may use the scoped format (``{"markdown": {...}, "json": {...}}``) or the
    legacy flat one (``{"heading1": "...", "string": "..."}``). A missing, unreadable or
    non-object layer is ignored, and so is any single value that is not a valid style:
    that token keeps the value of the previous layer.
    """

    def __init__(
        self,
        theme_path: Path | str | None = None,
        user_theme_path: Path | str | None = None,
    ):
        """Initialize the theme loader.

        Args:
            theme_path: Theme JSON file replacing the packaged one, or None for the packaged one
            user_theme_path: User theme JSON file, or None for ``./theme.json``
        """
        self.theme_path = self._resolve_theme_path(theme_path)
        self.user_theme_path = (
            Path(user_theme_path)
            if user_theme_path is not None
            else Path.cwd() / USER_THEME_FILENAME
        )

    @staticmethod
    def _default_theme_path() -> Path:
        """Get the packaged theme.json path."""
        return Path(__file__).resolve().parent / "theme.json"

    def _resolve_theme_path(self, theme_path: Path | str | None) -> Path | None:
        """Resolve the theme path, using the packaged one if None."""
        if theme_path is None:
            default_path = self._default_theme_path()
            return default_path if default_path.exists() else None
        return Path(theme_path)

    @staticmethod
    def _read_layer(path: Path | None) -> dict | None:
        """The JSON object stored at ``path``, or None if there is none."""
        if path is None:
            return None
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None
        return raw if isinstance(raw, dict) else None

    @staticmethod
    def _is_scoped_format(raw: dict) -> bool:
        """Whether a layer uses the scoped format."""
        return any(scope in raw for scope in THEME_SCOPES)

    @staticmethod
    def _flat_scope(key: str) -> str:
        """The scope a key of a flat (legacy) layer belongs to."""
        for scope in THEME_SCOPES:
            if key in SCOPE_ALIASES[scope] or key in DEFAULT_THEME[scope]:
                return scope
        return "common"

    def _entries(self, raw: dict) -> list[tuple[str, str, object]]:
        """``(scope, key, value)`` for every entry of a layer; unknown sections are dropped."""
        if self._is_scoped_format(raw):
            return [
                (scope, key, value)
                for scope in THEME_SCOPES
                if isinstance(section := raw.get(scope), dict)
                for key, value in section.items()
            ]
        return [(self._flat_scope(key), key, value) for key, value in raw.items()]

    @staticmethod
    def _parse_value(value: object) -> ThemeValue | None:
        """A parsed style or colour list, or None if ``value`` is not valid."""
        if isinstance(value, list):
            colors = [item for item in value if is_color(item)]
            return colors or None
        return StyleParser.try_parse(value)

    def load_scoped(self) -> ScopedTheme:
        """Every scope's tokens after merging the three layers (aliases resolved)."""
        merged: ScopedTheme = {scope: {} for scope in THEME_SCOPES}
        layers = [
            [
                (scope, key, value)
                for scope in THEME_SCOPES
                for key, value in DEFAULT_THEME[scope].items()
            ]
        ]
        for path in (self.theme_path, self.user_theme_path):
            raw = self._read_layer(path)
            if raw is not None:
                layers.append(self._entries(raw))
        for entries in layers:
            for scope, key, value in entries:
                parsed = self._parse_value(value)
                if parsed is not None:
                    merged[scope][SCOPE_ALIASES[scope].get(key, key)] = parsed
        return merged

    def styles_for(self, scope: str | None) -> dict[str, Style]:
        """Syntax styles for a language: ``common`` with ``scope`` on top."""
        scoped = self.load_scoped()
        merged = dict(scoped["common"])
        if scope is not None and scope != "common":
            merged.update(scoped.get(scope, {}))
        return {key: value for key, value in merged.items() if isinstance(value, Style)}

    def csv_values(self) -> dict[str, ThemeValue]:
        """``common`` with the ``csv`` scope on top, colour lists included."""
        scoped = self.load_scoped()
        return {**scoped["common"], **scoped["csv"]}

    def load(self) -> dict[str, ThemeValue]:
        """Every scope flattened into one map, later scopes winning (backward compatibility).

        Editors use :meth:`styles_for` instead, which keeps the scopes apart.
        """
        flat: dict[str, ThemeValue] = {}
        for tokens in self.load_scoped().values():
            flat.update(tokens)
        return flat
