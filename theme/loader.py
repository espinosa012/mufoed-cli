"""Theme loader for loading and merging theme configurations."""

from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style

from .aliases import SCOPE_ALIASES
from .defaults import DEFAULT_THEME, THEME_SCOPES
from .parser import StyleParser


class ThemeLoader:
    """Loads and merges theme configurations from JSON files.
    
    Supports both:
    - Scoped format: {"markdown": {...}, "json": {...}}
    - Flat format (legacy): {"heading1": "...", "string": "..."}
    """

    def __init__(self, theme_path: Path | str | None = None):
        """Initialize the theme loader.
        
        Args:
            theme_path: Path to theme JSON file, or None for default
        """
        self.theme_path = self._resolve_theme_path(theme_path)

    @staticmethod
    def _default_theme_path() -> Path:
        """Get the default theme.json path."""
        return Path(__file__).resolve().parent.parent / "theme.json"

    def _resolve_theme_path(self, theme_path: Path | str | None) -> Path | None:
        """Resolve the theme path, using default if None.
        
        Args:
            theme_path: User-provided path or None
            
        Returns:
            Resolved path or None if default doesn't exist
        """
        if theme_path is None:
            default_path = self._default_theme_path()
            return default_path if default_path.exists() else None
        return Path(theme_path)

    def _load_raw_theme(self) -> dict | None:
        """Load raw JSON theme data from file.
        
        Returns:
            Dictionary of theme data or None if loading failed
        """
        if self.theme_path is None:
            return None

        try:
            raw = json.loads(self.theme_path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else None
        except (OSError, json.JSONDecodeError):
            return None

    def _merge_scoped_theme(self, raw: dict) -> dict[str, dict]:
        """Merge scoped theme format with defaults.
        
        Args:
            raw: Raw theme dictionary with scope keys
            
        Returns:
            Merged theme by scope
        """
        merged = {scope: dict(DEFAULT_THEME[scope]) for scope in THEME_SCOPES}
        
        for scope in THEME_SCOPES:
            section = raw.get(scope)
            if isinstance(section, dict):
                merged[scope].update(section)
        
        return merged

    def _merge_flat_theme(self, raw: dict) -> dict[str, dict]:
        """Merge flat (legacy) theme format with defaults.
        
        Args:
            raw: Raw theme dictionary with flat keys
            
        Returns:
            Merged theme organized by scope
        """
        merged = {scope: dict(DEFAULT_THEME[scope]) for scope in THEME_SCOPES}
        
        for key, value in raw.items():
            assigned = False
            
            # Try to assign to appropriate scope based on aliases/defaults
            for scope in THEME_SCOPES:
                aliases = SCOPE_ALIASES[scope]
                defaults = DEFAULT_THEME[scope]
                
                if key in aliases or key in defaults:
                    merged[scope][key] = value
                    assigned = True
                    break
            
            # Fallback to common scope
            if not assigned:
                merged["common"][key] = value
        
        return merged

    def _is_scoped_format(self, raw: dict) -> bool:
        """Check if theme uses scoped format.
        
        Args:
            raw: Raw theme dictionary
            
        Returns:
            True if scoped format, False if flat
        """
        return any(scope in raw for scope in THEME_SCOPES)

    def load(self) -> dict[str, Style | list[str]]:
        """Load and parse the complete theme.
        
        Returns:
            Dictionary mapping token names to Rich Style objects or color lists
        """
        # Start with defaults
        merged_by_scope = {scope: dict(DEFAULT_THEME[scope]) for scope in THEME_SCOPES}
        
        # Load and merge user theme if available
        raw = self._load_raw_theme()
        if raw is not None:
            if self._is_scoped_format(raw):
                merged_by_scope = self._merge_scoped_theme(raw)
            else:
                merged_by_scope = self._merge_flat_theme(raw)

        # Convert to final format with parsed styles
        return self._parse_merged_theme(merged_by_scope)

    def _parse_merged_theme(self, merged_by_scope: dict[str, dict]) -> dict[str, Style | list[str]]:
        """Parse merged theme values into Style objects.
        
        Args:
            merged_by_scope: Merged theme organized by scope
            
        Returns:
            Dictionary with parsed styles
        """
        styles: dict[str, Style | list[str]] = {}
        
        for scope in THEME_SCOPES:
            for key, value in merged_by_scope[scope].items():
                # Apply aliases
                aliases = SCOPE_ALIASES[scope]
                token_name = aliases.get(key, key)
                
                # Parse value based on type
                if isinstance(value, str):
                    styles[token_name] = StyleParser.parse(value)
                elif isinstance(value, list) and all(isinstance(item, str) for item in value):
                    # Keep lists as-is (e.g., column_colors)
                    styles[token_name] = value
                else:
                    # Keep other types as-is
                    styles[token_name] = value
        
        return styles
