"""Theme builders for TextArea, CSV, explorer and the app's Textual theme."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rich.style import Style
from textual.theme import Theme
from textual.widgets.text_area import TextAreaTheme

from .defaults import DEFAULT_THEME
from .loader import ThemeLoader
from .parser import StyleParser, resolve_color

APP_THEME_NAME = "vg-notebook"
"""Name of the Textual theme built from the palette."""

EXPLORER_GIT_STYLES = {
    "M": "$yellow",
    "A": "$green",
    "?": "dim $green",
    "U": "bold $red",
    "R": "$cyan",
}
"""Style of each git mark shown after a file name in the explorer."""

EXPLORER_MATCH_STYLE = "bold $yellow"
"""How the matching part of a name is shown while the explorer is filtering."""


def build_text_area_theme(
    theme_path: Path | str | None = None, *, scope: str | None = None
) -> TextAreaTheme:
    """Build the TextAreaTheme of one theme scope (``common`` plus ``scope``).

    The base colours (background, text, gutter, cursor, current line, selection) come
    from the palette.

    Args:
        theme_path: Theme JSON file replacing the packaged one, or None for the packaged one
        scope: Theme scope of the language (``"markdown"``, ``"json"``...), or None for
            languages that only use ``common``

    Returns:
        A TextAreaTheme named ``vg_notebook-<scope>`` (``vg_notebook`` without a scope)

    Example:
        >>> build_text_area_theme(scope="json").name
        'vg_notebook-json'
    """
    loader = ThemeLoader(theme_path)
    syntax_styles = loader.styles_for(scope)
    palette = loader.palette()
    background = palette["background"]
    foreground = palette["foreground"]

    return TextAreaTheme(
        name=f"vg_notebook-{scope}" if scope else "vg_notebook",
        base_style=Style(color=foreground, bgcolor=background),
        gutter_style=Style(color=palette["comment"], bgcolor=background),
        cursor_style=Style(color=background, bgcolor=foreground),
        cursor_line_style=Style(bgcolor=palette["current_line"]),
        cursor_line_gutter_style=Style(bgcolor=palette["current_line"], bold=True),
        selection_style=Style(bgcolor=palette["selection"]),
        bracket_matching_style=Style(bgcolor=palette["selection"], bold=True),
        syntax_styles=syntax_styles,
    )


def build_app_theme(loader: ThemeLoader | None = None) -> Theme:
    """The app's Textual theme (``vg-notebook``), built from the ``ui`` roles and the palette.

    With the default palette and roles it matches Textual's built-in ``dracula`` theme.
    """
    loader = loader or ThemeLoader()
    roles = loader.ui_colors()
    return Theme(
        name=APP_THEME_NAME,
        primary=roles["primary"],
        secondary=roles["secondary"],
        accent=roles["accent"],
        warning=roles["warning"],
        error=roles["error"],
        success=roles["success"],
        foreground=roles["foreground"],
        background=roles["background"],
        surface=roles["surface"],
        panel=roles["panel"],
        dark=True,
        variables={"button-color-foreground": roles["background"]},
    )


@dataclass(frozen=True)
class ExplorerStyles:
    """Explorer colours resolved from the palette."""

    git: dict[str, Style]
    """Style of each git mark (``M``, ``A``, ``?``, ``U``, ``R``)."""
    match: Style
    """Style of the matching part of a name while filtering."""


def load_explorer_styles(loader: ThemeLoader | None = None) -> ExplorerStyles:
    """The explorer's git-mark and filter styles, with the palette colours."""
    palette = (loader or ThemeLoader()).palette()
    return ExplorerStyles(
        git={
            mark: StyleParser.parse(style, palette) for mark, style in EXPLORER_GIT_STYLES.items()
        },
        match=StyleParser.parse(EXPLORER_MATCH_STYLE, palette),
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
    all_styles = loader.csv_values()
    palette = loader.palette()
    defaults = DEFAULT_THEME["csv"]

    # The loader already dropped invalid colours and kept the previous layer's list
    column_colors = all_styles.get("column_colors")
    if not isinstance(column_colors, list):
        column_colors = [
            color
            for item in defaults["column_colors"]
            if (color := resolve_color(item, palette)) is not None
        ]

    # Extract header_active style
    header_active = all_styles.get("header_active")
    if not isinstance(header_active, Style):
        header_active = StyleParser.parse(defaults["header_active"], palette)

    # Extract cursor_row style
    cursor_row = all_styles.get("cursor_row")
    if not isinstance(cursor_row, Style):
        cursor_row = StyleParser.parse(defaults["cursor_row"], palette)

    return {
        "column_colors": column_colors,
        "header_active": header_active,
        "cursor_row": cursor_row,
    }
