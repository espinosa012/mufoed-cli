"""Default theme configuration for vg-notebook.

Based on the Dracula color scheme.
"""

from __future__ import annotations

# Theme scopes (language/context categories)
THEME_SCOPES = ("common", "markdown", "json", "python", "shell", "env", "csv")

# Default theme configuration (Dracula-inspired)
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
        # Also in common so languages without a scope (toml, yaml, js...) keep them
        "keyword": "#ff79c6",
        "function": "#50fa7b",
        "comment": "dim #6272a4",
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

# Base editor colors (Dracula)
BASE_COLORS = {
    "background": "#282a36",
    "foreground": "#f8f8f2",
    "current_line": "#343746",
    "comment": "#6272a4",
    "selection": "#44475a",
}
