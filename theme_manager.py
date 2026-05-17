from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style
from textual.widgets._text_area import TextAreaTheme


def _default_theme_path() -> Path:
    return Path(__file__).resolve().parent / "theme.json"

DEFAULT_THEME = {
    "common": {
        "bold": "bold",
        "italic": "italic",
        "strikethrough": "strike dim",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "boolean": "#ff79c6",
        "punctuation.bracket": "#f8f8f2",
        "punctuation.delimiter": "#6272a4",
    },
    "markdown": {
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
        "inline_code": "#f1fa8c",
        "text.literal": "#50fa7b",
        "link.uri": "underline #8be9fd",
        "link.label": "bold #bd93f9",
        "list.marker": "#f1fa8c",
        "punctuation.special": "dim #6272a4",
        "info_string": "bold italic #bd93f9",
        "string.escape": "#ff79c6",
    },
    "json": {
        "json.label": "bold #8be9fd",
        "json.null": "#ff79c6",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "boolean": "#50fa7b",
        "punctuation.bracket": "#f8f8f2",
        "punctuation.delimiter": "#6272a4",
    },
    "python": {
        "keyword": "#ff79c6",
        "function": "#50fa7b",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "comment": "dim #6272a4",
    },
    "shell": {
        "keyword": "#ff79c6",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "comment": "dim #6272a4",
        "function": "#50fa7b",
    },
    "env": {
        "env.key": "bold #8be9fd",
        "string": "#f1fa8c",
        "number": "#bd93f9",
        "comment": "dim #6272a4",
    },
    "csv": {
        "column_colors": [
            "#8be9fd",
            "#50fa7b",
            "#ffb86c",
            "#bd93f9",
            "#ff79c6",
            "#f1fa8c",
            "#6272a4",
        ],
        "header_active": "bold underline #282a36 on #f1fa8c",
        "cursor_row": "on #343746",
    },
}

THEME_SCOPES = ("common", "markdown", "json", "python", "shell", "env", "csv")

MARKDOWN_ALIASES = {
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

JSON_ALIASES = {
    "json.key": "json.label",
    "json.value.null": "json.null",
}

ENV_ALIASES = {
    "env.property": "env.key",
}

SCOPE_ALIASES = {
    "common": {},
    "markdown": MARKDOWN_ALIASES,
    "json": JSON_ALIASES,
    "python": {},
    "shell": {},
    "env": ENV_ALIASES,
    "csv": {},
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
    i = 0
    while i < len(parts):
        part = parts[i]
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
        elif part == "on" and i + 1 < len(parts):
            bgcolor = parts[i + 1]
            i += 1
        else:
            color = part
        i += 1
    return Style(
        color=color,
        bgcolor=bgcolor,
        bold=bold,
        italic=italic,
        underline=underline,
        strike=strikethrough,
        dim=dim,
    )


def load_theme(theme_path: Path | str | None = None) -> dict[str, Style | list[str]]:
    if theme_path is None:
        default_path = _default_theme_path()
        theme_path = default_path if default_path.exists() else None

    merged_by_scope = {scope: dict(DEFAULT_THEME[scope]) for scope in THEME_SCOPES}

    if theme_path is not None:
        theme_path = Path(theme_path)
        try:
            raw = json.loads(theme_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                if any(scope in raw for scope in THEME_SCOPES):
                    for scope in THEME_SCOPES:
                        section = raw.get(scope)
                        if isinstance(section, dict):
                            merged_by_scope[scope].update(section)
                else:
                    # Backward-compatible flat schema.
                    for key, value in raw.items():
                        assigned = False
                        for scope in THEME_SCOPES:
                            aliases = SCOPE_ALIASES[scope]
                            defaults = DEFAULT_THEME[scope]
                            if key in aliases or key in defaults:
                                merged_by_scope[scope][key] = value
                                assigned = True
                                break
                        if not assigned:
                            merged_by_scope["common"][key] = value
        except (OSError, json.JSONDecodeError):
            pass

    styles: dict[str, Style | list[str]] = {}
    for scope in THEME_SCOPES:
        for key, value in merged_by_scope[scope].items():
            aliases = SCOPE_ALIASES[scope]
            token_name = aliases.get(key, key)
            if isinstance(value, str):
                styles[token_name] = _parse_style_string(value)
            elif isinstance(value, list) and all(isinstance(item, str) for item in value):
                styles[token_name] = value
            else:
                styles[token_name] = value
    return styles


def build_text_area_theme(theme_path: Path | str | None = None) -> TextAreaTheme:
    syntax_styles = {
        key: value
        for key, value in load_theme(theme_path).items()
        if isinstance(value, Style)
    }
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


def load_csv_theme(theme_path: Path | str | None = None) -> dict[str, Style | list[str]]:
    styles = load_theme(theme_path)
    column_colors = styles.get("column_colors", DEFAULT_THEME["csv"]["column_colors"])
    if not isinstance(column_colors, list) or not all(
        isinstance(item, str) for item in column_colors
    ):
        column_colors = DEFAULT_THEME["csv"]["column_colors"]
    header_active = styles.get("header_active")
    if not isinstance(header_active, Style):
        header_active = _parse_style_string(DEFAULT_THEME["csv"]["header_active"])
    cursor_row = styles.get("cursor_row")
    if not isinstance(cursor_row, Style):
        cursor_row = _parse_style_string(DEFAULT_THEME["csv"]["cursor_row"])
    return {
        "column_colors": column_colors,
        "header_active": header_active,
        "cursor_row": cursor_row,
    }
