"""Theme loader: merges the theme layers and keeps every scope apart."""

from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style

from mufoed_cli.managers import paths

from .aliases import SCOPE_ALIASES
from .defaults import DEFAULT_PALETTE, DEFAULT_THEME, DEFAULT_UI, THEME_META_SECTIONS, THEME_SCOPES
from .parser import Palette, StyleParser, is_hex_color, resolve_color

USER_THEME_FILENAME = paths.USER_THEME_FILENAME
"""The user's theme, in the user's configuration folder (next to ``config.json``)."""

THEMES_DIR = Path(__file__).resolve().parent / "themes"
"""Bundled themes, one ``<name>.json`` each."""

DEFAULT_THEME_NAME = "dracula"
"""The bundled theme used when the user's ``theme.json`` does not choose one with ``base``."""


def available_themes() -> list[str]:
    """Names of the bundled themes, sorted."""
    return sorted(path.stem for path in THEMES_DIR.glob("*.json"))


def theme_file(name: str) -> Path:
    """The file of the bundled theme ``name``."""
    return THEMES_DIR / f"{name}.json"


ThemeValue = Style | list[str]
ScopedTheme = dict[str, dict[str, ThemeValue]]


class ThemeLoader:
    """Loads the theme as three layers, each merged token by token over the previous one.

    1. ``DEFAULT_THEME`` (built in).
    2. The bundled theme chosen by the user layer's ``base`` (``dracula`` by default), or
       ``theme_path`` when given.
    3. The user's ``theme.json`` in the configuration folder, or ``user_theme_path``.

    A layer may use the scoped format (``{"markdown": {...}, "json": {...}}``) or the
    legacy flat one (``{"heading1": "...", "string": "..."}``). A missing, unreadable or
    non-object layer is ignored, and so is any single value that is not a valid style:
    that token keeps the value of the previous layer.

    In both formats a layer may also have a ``palette`` (name → ``#rrggbb``) and ``ui``
    (Textual role → ``$name`` or ``#rrggbb``). The palettes are merged first, and every
    ``$name`` of every layer resolves against that final palette, so changing a colour in
    the user's palette changes the packaged tokens that use it.
    """

    def __init__(
        self,
        theme_path: Path | str | None = None,
        user_theme_path: Path | str | None = None,
    ):
        """Initialize the theme loader.

        Args:
            theme_path: Theme JSON file replacing the bundled one (``base`` is then
                ignored), or None for the bundled theme the user's ``base`` chooses
            user_theme_path: User theme JSON file, or None for ``theme.json`` in the
                user's configuration folder (``paths.user_theme_file()``)
        """
        self.user_theme_path = (
            Path(user_theme_path) if user_theme_path is not None else paths.user_theme_file()
        )
        self.base_name = self._chosen_base()
        """The bundled theme the user layer chooses (``dracula`` without a valid ``base``)."""
        self.theme_path = self._resolve_theme_path(theme_path)

    @staticmethod
    def _default_theme_path() -> Path:
        """The default bundled theme (``themes/dracula.json``)."""
        return theme_file(DEFAULT_THEME_NAME)

    def _chosen_base(self) -> str:
        """The user layer's ``base`` if it names a bundled theme, else ``dracula``."""
        raw = self._read_layer(self.user_theme_path)
        base = raw.get("base") if raw is not None else None
        return base if isinstance(base, str) and base in available_themes() else DEFAULT_THEME_NAME

    def _resolve_theme_path(self, theme_path: Path | str | None) -> Path | None:
        """Resolve the theme path, using the chosen bundled theme if None."""
        if theme_path is None:
            path = theme_file(self.base_name)
            return path if path.exists() else None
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

    def _layers(self) -> list[dict]:
        """The packaged (or ``theme_path``) and user layers that exist, in merge order."""
        return [
            raw
            for path in (self.theme_path, self.user_theme_path)
            if (raw := self._read_layer(path)) is not None
        ]

    @staticmethod
    def _section(raw: dict, name: str) -> dict:
        """A meta section of a layer (``palette`` / ``ui``), or {} if it is not an object."""
        section = raw.get(name)
        return section if isinstance(section, dict) else {}

    def palette(self) -> dict[str, str]:
        """Every palette colour after merging the layers (``#rrggbb``, lowercase)."""
        merged = dict(DEFAULT_PALETTE)
        for raw in self._layers():
            for name, value in self._section(raw, "palette").items():
                if is_hex_color(value):
                    merged[name] = value.lower()
        return merged

    def ui_colors(self, palette: Palette | None = None) -> dict[str, str]:
        """Every interface role (``primary``, ``background``...) resolved to a colour.

        Each layer's ``ui`` may set a known role to a ``$name`` of the palette or a
        ``#rrggbb``; anything else keeps the previous layer's value.
        """
        palette = self.palette() if palette is None else palette
        merged = {role: resolve_color(value, palette) or "" for role, value in DEFAULT_UI.items()}
        for raw in self._layers():
            for role, value in self._section(raw, "ui").items():
                if role not in DEFAULT_UI:
                    continue
                color = resolve_color(value, palette)
                if color is not None and is_hex_color(color):
                    merged[role] = color.lower()
        return merged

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
        return [
            (self._flat_scope(key), key, value)
            for key, value in raw.items()
            if key not in THEME_META_SECTIONS
        ]

    @staticmethod
    def _parse_value(value: object, palette: Palette) -> ThemeValue | None:
        """A parsed style or colour list, or None if ``value`` is not valid."""
        if isinstance(value, list):
            colors = [
                color for item in value if (color := resolve_color(item, palette)) is not None
            ]
            return colors or None
        return StyleParser.try_parse(value, palette)

    def load_scoped(self) -> ScopedTheme:
        """Every scope's tokens after merging the three layers (aliases and ``$name`` resolved)."""
        palette = self.palette()
        merged: ScopedTheme = {scope: {} for scope in THEME_SCOPES}
        layers = [
            [
                (scope, key, value)
                for scope in THEME_SCOPES
                for key, value in DEFAULT_THEME[scope].items()
            ]
        ]
        layers.extend(self._entries(raw) for raw in self._layers())
        for entries in layers:
            for scope, key, value in entries:
                parsed = self._parse_value(value, palette)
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
