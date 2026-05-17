"""Token name aliases for backward compatibility and convenience."""

from __future__ import annotations

# Markdown token aliases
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

# JSON token aliases
JSON_ALIASES = {
    "json.key": "json.label",
    "json.value.null": "json.null",
}

# ENV token aliases
ENV_ALIASES = {
    "env.property": "env.key",
}

# Scope-specific aliases mapping
SCOPE_ALIASES = {
    "common": {},
    "markdown": MARKDOWN_ALIASES,
    "json": JSON_ALIASES,
    "python": {},
    "shell": {},
    "env": ENV_ALIASES,
    "csv": {},
}
