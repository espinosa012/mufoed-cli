"""Read-only rendered view of a Markdown text (links never navigate nor open)."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Markdown


class MarkdownPreview(VerticalScroll):
    """A scrollable, focusable snapshot of ``text`` rendered as Markdown.

    Textual's ``MarkdownViewer`` navigates on link clicks even with ``open_links=False``,
    so the preview wraps a plain ``Markdown`` instead.
    """

    DEFAULT_CSS = """
    MarkdownPreview {
        height: 1fr;
        padding: 0 1;
    }
    """

    def __init__(self, text: str, *, id: str | None = None) -> None:
        super().__init__(id=id, classes="markdown-preview")
        self._text = text

    def compose(self) -> ComposeResult:
        yield Markdown(self._text, open_links=False)

    @property
    def document(self) -> Markdown:
        return self.query_one(Markdown)
