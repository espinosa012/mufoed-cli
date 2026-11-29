"""Language registry: the single source of truth for language support.

Each :class:`LanguageSupport` says how a language is recognised from a file name,
which tree-sitter grammar and highlight query it uses (when we register our own),
which editing assistants run and which characters auto-close. To add a language,
add an entry to :data:`REGISTRY` (openspec change ``language-registry``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tree_sitter import Language

from vg_notebook.editing.assistants import (
    EditingAssistant,
    EnvAssistant,
    JsonAssistant,
    MarkdownAssistant,
)

PROSE_PAIRS: frozenset[str] = frozenset({"(", "[", "{", '"'})
"""Auto-closing openers in prose (Markdown, plain text): no single quote."""

CODE_PAIRS: frozenset[str] = frozenset({"(", "[", "{", '"', "'"})
"""Auto-closing openers in code."""

MARKDOWN_LEVEL_QUERY = """
(atx_heading (atx_h1_marker) @heading1.marker (inline) @heading1)
(atx_heading (atx_h2_marker) @heading2.marker (inline) @heading2)
(atx_heading (atx_h3_marker) @heading3.marker (inline) @heading3)
(atx_heading (atx_h4_marker) @heading4.marker (inline) @heading4)
(atx_heading (atx_h5_marker) @heading5.marker (inline) @heading5)
(atx_heading (atx_h6_marker) @heading6.marker (inline) @heading6)

(setext_heading (paragraph) @heading1 (setext_h1_underline) @heading1.marker)
(setext_heading (paragraph) @heading2 (setext_h2_underline) @heading2.marker)

[
  (link_title)
  (indented_code_block)
  (fenced_code_block)
] @text.literal

[(fenced_code_block_delimiter)] @punctuation.delimiter

(code_fence_content) @none

[(link_destination)] @link.uri
[(link_label)] @link.label

[
  (list_marker_plus)
  (list_marker_minus)
  (list_marker_star)
  (list_marker_dot)
  (list_marker_parenthesis)
  (thematic_break)
] @list.marker

[
  (block_quote_marker)
] @punctuation.special

[(backslash_escape)] @string.escape
"""

ENV_HIGHLIGHT_QUERY = """
(comment) @comment

(variable_assignment
  (variable_name) @env.key)

(number) @number
(string) @string
(raw_string) @string
"""


def _markdown_grammar() -> Language:
    import tree_sitter_markdown

    return Language(tree_sitter_markdown.language())


def _bash_grammar() -> Language:
    import tree_sitter_bash

    return Language(tree_sitter_bash.language())


def is_env_filename(name: str) -> bool:
    """``.env``, ``.env.<anything>`` and ``<anything>.env``."""
    return name == ".env" or name.startswith(".env.") or name.endswith(".env")


@dataclass(frozen=True)
class LanguageSupport:
    """Everything the editor needs to know about one language."""

    name: str
    label: str
    """Name shown to the user (status bar)."""
    extensions: frozenset[str] = frozenset()
    filename_rule: Callable[[str], bool] | None = None
    grammar: Callable[[], Language] | None = None
    highlight_query: str | None = None
    assistants: tuple[type[EditingAssistant], ...] = ()
    pairs: frozenset[str] = CODE_PAIRS
    theme_scope: str | None = None
    """Theme section applied on top of ``common`` (None: ``common`` only)."""
    soft_wrap: bool = False
    """Whether new editors wrap long lines (prose: Markdown, plain text)."""

    def matches(self, path: Path) -> bool:
        if self.filename_rule is not None and self.filename_rule(path.name):
            return True
        return path.suffix.lower() in self.extensions


def _builtin(
    name: str, label: str, *extensions: str, theme_scope: str | None = None
) -> LanguageSupport:
    """A language highlighted by Textual's own grammar and query."""
    return LanguageSupport(
        name=name, label=label, extensions=frozenset(extensions), theme_scope=theme_scope
    )


REGISTRY: tuple[LanguageSupport, ...] = (
    # First: a file name rule beats the extension (``prod.env``).
    LanguageSupport(
        name="env",
        label="Env",
        filename_rule=is_env_filename,
        grammar=_bash_grammar,
        highlight_query=ENV_HIGHLIGHT_QUERY,
        assistants=(EnvAssistant,),
        theme_scope="env",
    ),
    LanguageSupport(
        name="markdown",
        label="Markdown",
        extensions=frozenset({".md"}),
        grammar=_markdown_grammar,
        highlight_query=MARKDOWN_LEVEL_QUERY,
        assistants=(MarkdownAssistant,),
        pairs=PROSE_PAIRS,
        theme_scope="markdown",
        soft_wrap=True,
    ),
    LanguageSupport(
        name="json",
        label="JSON",
        extensions=frozenset({".json"}),
        assistants=(JsonAssistant,),
        theme_scope="json",
    ),
    _builtin("python", "Python", ".py", theme_scope="python"),
    _builtin("toml", "TOML", ".toml"),
    _builtin("yaml", "YAML", ".yaml", ".yml"),
    _builtin("html", "HTML", ".html"),
    _builtin("css", "CSS", ".css"),
    _builtin("javascript", "JavaScript", ".js"),
    _builtin("typescript", "TypeScript", ".ts"),
    _builtin("bash", "Shell", ".sh", theme_scope="shell"),
    _builtin("sql", "SQL", ".sql"),
)

PLAIN_TEXT = LanguageSupport(name="", label="Plain text", pairs=PROSE_PAIRS, soft_wrap=True)
"""Support for files without a recognised language."""

_BY_NAME = {support.name: support for support in REGISTRY}


def support_for_path(path: Path) -> LanguageSupport | None:
    """The registry entry that recognises ``path``, or None."""
    return next((support for support in REGISTRY if support.matches(path)), None)


def support_for_language(name: str | None) -> LanguageSupport:
    """The registry entry for a TextArea language name (``PLAIN_TEXT`` if unknown)."""
    return _BY_NAME.get(name or "", PLAIN_TEXT)
