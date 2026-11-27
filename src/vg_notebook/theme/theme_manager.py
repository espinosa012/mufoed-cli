"""Backward compatibility shim for theme_manager.

This module maintains backward compatibility with code that imports from
theme_manager. New code should import from the theme package instead.

Deprecated:
    from vg_notebook.theme.theme_manager import build_text_area_theme, load_theme
    
Preferred:
    from vg_notebook.theme import build_text_area_theme
    from vg_notebook.theme.loader import ThemeLoader
"""

from __future__ import annotations

import warnings
from pathlib import Path

from rich.style import Style

# Import from new theme package
from vg_notebook.theme import build_text_area_theme, load_csv_theme
from vg_notebook.theme.defaults import DEFAULT_THEME
from vg_notebook.theme.loader import ThemeLoader
from vg_notebook.theme.parser import StyleParser

__all__ = [
    "build_text_area_theme",
    "load_csv_theme",
    "load_theme",
    "DEFAULT_THEME",
    "_parse_style_string",
    "_default_theme_path",
]


def _default_theme_path() -> Path:
    """Get default theme path (deprecated).
    
    Deprecated:
        Use ThemeLoader._default_theme_path() instead.
    """
    return ThemeLoader._default_theme_path()


def _parse_style_string(style_str: str) -> Style:
    """Parse style string (deprecated).
    
    This function is provided for backward compatibility.
    New code should use StyleParser.parse() directly.
    
    Args:
        style_str: Space-separated style specification
        
    Returns:
        Rich Style object
        
    Deprecated:
        Use StyleParser.parse() instead:
        >>> from theme.parser import StyleParser
        >>> style = StyleParser.parse("bold #ff79c6")
    """
    return StyleParser.parse(style_str)


def load_theme(theme_path: Path | str | None = None) -> dict[str, Style | list[str]]:
    """Load theme configuration (deprecated).
    
    This function is provided for backward compatibility.
    New code should use ThemeLoader directly.
    
    Args:
        theme_path: Path to theme JSON file, or None for default
        
    Returns:
        Dictionary mapping token names to Rich Style objects or color lists
        
    Deprecated:
        Use ThemeLoader instead:
        >>> from theme.loader import ThemeLoader
        >>> loader = ThemeLoader(theme_path)
        >>> styles = loader.load()
    """
    loader = ThemeLoader(theme_path)
    return loader.load()
