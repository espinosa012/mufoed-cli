"""Theme builders for TextArea and CSV components."""

from __future__ import annotations

from pathlib import Path

from rich.style import Style
from textual.widgets._text_area import TextAreaTheme

from .defaults import BASE_COLORS, DEFAULT_THEME
from .loader import ThemeLoader
from .parser import StyleParser


def build_text_area_theme(theme_path: Path | str | None = None) -> TextAreaTheme:
    """Build a TextAreaTheme from a theme file.
    
    Args:
        theme_path: Path to theme JSON file, or None for default
        
    Returns:
        Configured TextAreaTheme for vg-notebook
        
    Example:
        >>> theme = build_text_area_theme()
        >>> theme.name
        'vg_notebook'
    """
    loader = ThemeLoader(theme_path)
    all_styles = loader.load()
    
    # Extract only Style objects (not lists) for syntax highlighting
    syntax_styles = {
        key: value
        for key, value in all_styles.items()
        if isinstance(value, Style)
    }
    
    return TextAreaTheme(
        name="vg_notebook",
        base_style=Style(
            color=BASE_COLORS["foreground"],
            bgcolor=BASE_COLORS["background"],
        ),
        gutter_style=Style(
            color=BASE_COLORS["comment"],
            bgcolor=BASE_COLORS["background"],
        ),
        cursor_style=Style(
            color=BASE_COLORS["background"],
            bgcolor=BASE_COLORS["foreground"],
        ),
        cursor_line_style=Style(bgcolor=BASE_COLORS["current_line"]),
        cursor_line_gutter_style=Style(
            bgcolor=BASE_COLORS["current_line"],
            bold=True,
        ),
        selection_style=Style(bgcolor=BASE_COLORS["selection"]),
        bracket_matching_style=Style(
            bgcolor=BASE_COLORS["selection"],
            bold=True,
        ),
        syntax_styles=syntax_styles,
    )


def load_csv_theme(theme_path: Path | str | None = None) -> dict[str, Style | list[str]]:
    """Load CSV-specific theme configuration.
    
    Args:
        theme_path: Path to theme JSON file, or None for default
        
    Returns:
        Dictionary with CSV theme components:
        - column_colors: List of color strings
        - header_active: Style for active column header
        - cursor_row: Style for cursor row highlight
        
    Example:
        >>> csv_theme = load_csv_theme()
        >>> csv_theme["column_colors"]
        ['#8be9fd', '#50fa7b', ...]
    """
    loader = ThemeLoader(theme_path)
    all_styles = loader.load()
    
    # Extract column colors with validation
    column_colors = all_styles.get("column_colors", DEFAULT_THEME["csv"]["column_colors"])
    if not isinstance(column_colors, list) or not all(isinstance(c, str) for c in column_colors):
        column_colors = DEFAULT_THEME["csv"]["column_colors"]
    
    # Extract header_active style
    header_active = all_styles.get("header_active")
    if not isinstance(header_active, Style):
        header_active = StyleParser.parse(DEFAULT_THEME["csv"]["header_active"])
    
    # Extract cursor_row style
    cursor_row = all_styles.get("cursor_row")
    if not isinstance(cursor_row, Style):
        cursor_row = StyleParser.parse(DEFAULT_THEME["csv"]["cursor_row"])
    
    return {
        "column_colors": column_colors,
        "header_active": header_active,
        "cursor_row": cursor_row,
    }
