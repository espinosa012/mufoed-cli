from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style
from textual.widgets._text_area import TextAreaTheme

DEFAULT_THEME = {
    "heading1": "bold #ff79c6",
    "heading2": "bold #ffb86c",
    "heading3": "bold #f1fa8c",
    "heading4": "bold #50fa7b",
    "heading5": "bold #8be9fd",
    "heading6": "bold #bd93f9",
    "heading1.marker": "dim #6272a4",
    "heading2.marker": "dim #6272a4",
    "heading3.marker": "dim #6272a4",
    "heading4.marker": "dim #6272a4",
    "heading5.marker": "dim #6272a4",
    "heading6.marker": "dim #6272a4",
    "bold": "bold",
    "italic": "italic",
    "strikethrough": "strike dim",
    "inline_code": "#f1fa8c",
    "text.literal": "#50fa7b",
    "link.uri": "underline #8be9fd",
    "link.label": "bold #bd93f9",
    "list.marker": "#f1fa8c",
    "punctuation.special": "dim #6272a4",
    "punctuation.delimiter": "#6272a4",
    "info_string": "bold italic #bd93f9",
    "string.escape": "#ff79c6",
}

TOKEN_ALIASES = {
    "h1": "heading1",
    "h2": "heading2",
    "h3": "heading3",
    "h4": "heading4",
    "h5": "heading5",
    "h6": "heading6",
    "heading_1": "heading1",
    "heading_2": "heading2",
    "heading_3": "heading3",
    "heading_4": "heading4",
    "heading_5": "heading5",
    "heading_6": "heading6",
    "heading_1.marker": "heading1.marker",
    "heading_2.marker": "heading2.marker",
    "heading_3.marker": "heading3.marker",
    "heading_4.marker": "heading4.marker",
    "heading_5.marker": "heading5.marker",
    "heading_6.marker": "heading6.marker",
}


def _parse_style_string(style_str: str) -> Style:
    parts = style_str.split()
    color = None
    bgcolor = None
    bold = False
    italic = False
    underline = False
    strikethrough = False
    dim = False
    for part in parts:
        if part == "bold":
            bold = True
        elif part == "italic":
            italic = True
        elif part == "underline":
            underline = True
        elif part == "strikethrough":
            strikethrough = True
        elif part == "strike":
            strikethrough = True
        elif part == "dim":
            dim = True
        else:
            color = part
    return Style(
        color=color,
        bgcolor=bgcolor,
        bold=bold,
        italic=italic,
        underline=underline,
        strike=strikethrough,
        dim=dim,
    )


def load_theme(theme_path: Path | str | None = None) -> dict[str, Style]:
    if theme_path is not None:
        theme_path = Path(theme_path)
        try:
            raw = json.loads(theme_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                merged = {**DEFAULT_THEME, **raw}
            else:
                merged = dict(DEFAULT_THEME)
        except (OSError, json.JSONDecodeError):
            merged = dict(DEFAULT_THEME)
    else:
        merged = dict(DEFAULT_THEME)

    styles = {}
    for key, value in merged.items():
        token_name = TOKEN_ALIASES.get(key, key)
        styles[token_name] = _parse_style_string(value) if isinstance(value, str) else value
    return styles


def build_text_area_theme(theme_path: Path | str | None = None) -> TextAreaTheme:
    syntax_styles = load_theme(theme_path)
    return TextAreaTheme(
        name="vg_notebook",
        base_style=Style(color="#f8f8f2", bgcolor="#282a36"),
        gutter_style=Style(color="#6272a4", bgcolor="#282a36"),
        cursor_style=Style(color="#282a36", bgcolor="#f8f8f2"),
        cursor_line_style=Style(bgcolor="#343746"),
        cursor_line_gutter_style=Style(bgcolor="#343746", bold=True),
        selection_style=Style(bgcolor="#44475a"),
        bracket_matching_style=Style(bgcolor="#44475a", bold=True),
        syntax_styles=syntax_styles,
    )
