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

    @property
    def text(self) -> str:
        """The Markdown source last shown."""
        return self._text

    def update_text(self, text: str) -> None:
        """Render ``text`` instead (no-op if it did not change)."""
        if text == self._text:
            return
        self._text = text
        self.document.update(text)

    def scroll_to_fraction(self, fraction: float) -> None:
        """Scroll to ``fraction`` (0..1) of the scrollable height."""
        fraction = min(1.0, max(0.0, fraction))
        self.scroll_to(y=round(fraction * self.max_scroll_y), animate=False)
