"""Read-only rendered view of a Markdown text (links never navigate nor open)."""

from __future__ import annotations

from rich.markdown import Markdown as RichMarkdown
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.geometry import Region
from textual.widgets import Static


def _render(text: str) -> RichMarkdown:
    # hyperlinks=False shows links as "text (url)" with no link style, so nothing is clickable.
    return RichMarkdown(text, hyperlinks=False)


class MarkdownPreview(VerticalScroll):
    """A scrollable, focusable snapshot of ``text`` rendered as Markdown.

    The whole document is one ``Static`` holding a Rich ``Markdown`` renderable.
    Textual's ``Markdown`` widget mounts a widget per block, list item and cell
    (~500 for a 30 KB file), which takes seconds to mount, style and lay out; this
    costs one render whatever the number of blocks.
    """

    DEFAULT_CSS = """
    MarkdownPreview {
        height: 1fr;
        padding: 0 1;
        /* The width never changes when the scrollbar appears: one render less. */
        scrollbar-gutter: stable;
    }
    MarkdownPreview > Static {
        width: 1fr;
    }
    """

    def __init__(self, text: str, *, id: str | None = None) -> None:
        super().__init__(id=id, classes="markdown-preview")
        self._text = text

    def compose(self) -> ComposeResult:
        yield Static(_render(self._text))

    @property
    def document(self) -> Static:
        """The widget that shows the rendered Markdown."""
        return self.query_one(Static)

    @property
    def text(self) -> str:
        """The Markdown source last shown."""
        return self._text

    def update_text(self, text: str) -> None:
        """Render ``text`` instead (no-op if it did not change)."""
        if text == self._text:
            return
        self._text = text
        self.document.update(_render(text))

    def rendered_text(self) -> str:
        """The preview as it is painted now, as plain text (one line per row)."""
        document = self.document
        width, height = document.size
        lines = document.render_lines(Region(0, 0, width, height))
        return "\n".join(line.text.rstrip() for line in lines)

    def scroll_to_fraction(self, fraction: float) -> None:
        """Scroll to ``fraction`` (0..1) of the scrollable height."""
        fraction = min(1.0, max(0.0, fraction))
        self.scroll_to(y=round(fraction * self.max_scroll_y), animate=False)
