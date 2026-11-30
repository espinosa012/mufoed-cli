"""Default theme configuration for vg-notebook.

Based on the Dracula color scheme. Every colour lives in ``DEFAULT_PALETTE``; styles
refer to it with ``$name``.
"""

from __future__ import annotations

# Theme scopes (language/context categories)
THEME_SCOPES = ("common", "markdown", "json", "python", "shell", "env", "csv")

# Keys that are not token scopes: the palette, the interface roles and the chosen theme
THEME_META_SECTIONS = ("palette", "ui", "base")

# Named colours (Dracula). ``surface`` and ``panel`` come from Textual's ``dracula`` theme.
DEFAULT_PALETTE = {
    "background": "#282a36",
    "surface": "#2b2e3b",
    "panel": "#313442",
    "current_line": "#343746",
    "selection": "#44475a",
    "foreground": "#f8f8f2",
    "comment": "#6272a4",
    "cyan": "#8be9fd",
    "green": "#50fa7b",
    "orange": "#ffb86c",
    "pink": "#ff79c6",
    "purple": "#bd93f9",
    "red": "#ff5555",
    "yellow": "#f1fa8c",
}

# Textual theme roles of the interface, as palette references or hex colours
DEFAULT_UI = {
    "primary": "$purple",
    "secondary": "$comment",
    "accent": "$pink",
    "warning": "$orange",
    "error": "$red",
    "success": "$green",
    "foreground": "$foreground",
    "background": "$background",
    "surface": "$surface",
    "panel": "$panel",
}

# Default theme configuration (Dracula-inspired)
DEFAULT_THEME = {
    "common": {
        "bold": "bold",
        "italic": "italic",
        "strikethrough": "strike dim",
        "string": "$yellow",
        "number": "$purple",
        "boolean": "$pink",
        "punctuation.bracket": "$foreground",
        "punctuation.delimiter": "$comment",
        # Also in common so languages without a scope (toml, yaml, js...) keep them
        "keyword": "$pink",
        "function": "$green",
        "comment": "dim $comment",
    },
    "markdown": {
        "heading1": "bold $pink",
        "heading2": "bold $orange",
        "heading3": "bold $yellow",
        "heading4": "bold $green",
        "heading5": "bold $cyan",
        "heading6": "bold $purple",
        "heading1.marker": "dim $comment",
        "heading2.marker": "dim $comment",
        "heading3.marker": "dim $comment",
        "heading4.marker": "dim $comment",
        "heading5.marker": "dim $comment",
        "heading6.marker": "dim $comment",
        "inline_code": "$yellow",
        "text.literal": "$green",
        "link.uri": "underline $cyan",
        "link.label": "bold $purple",
        "list.marker": "$yellow",
        "punctuation.special": "dim $comment",
        "info_string": "bold italic $purple",
        "string.escape": "$pink",
    },
    "json": {
        "json.label": "bold $cyan",
        "json.null": "$pink",
        "string": "$yellow",
        "number": "$purple",
        "boolean": "$green",
        "punctuation.bracket": "$foreground",
        "punctuation.delimiter": "$comment",
    },
    "python": {
        "keyword": "$pink",
        "function": "$green",
        "string": "$yellow",
        "number": "$purple",
        "comment": "dim $comment",
    },
    "shell": {
        "keyword": "$pink",
        "string": "$yellow",
        "number": "$purple",
        "comment": "dim $comment",
        "function": "$green",
    },
    "env": {
        "env.key": "bold $cyan",
        "string": "$yellow",
        "number": "$purple",
        "comment": "dim $comment",
    },
    "csv": {
        "column_colors": [
            "$cyan",
            "$green",
            "$orange",
            "$purple",
            "$pink",
            "$yellow",
            "$comment",
        ],
        "header_active": "bold underline $background on $yellow",
        "cursor_row": "on $current_line",
    },
}
