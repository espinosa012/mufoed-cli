"""Full-screen side-by-side diff of two versions of a file."""

from __future__ import annotations

from textual import events
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Static

from mufoed_cli.editing.keys import KeyEnum
from mufoed_cli.editing.side_by_side import SideBySide, build_rows
from mufoed_cli.ui.widgets.side_by_side_view import SideBySideView

COMPARE_LIMIT = 2 * 1024 * 1024
"""Longest text (characters) the viewer compares."""

HINT = "n/F7: Next change  p/Shift+F7: Previous change  ←→: Scroll sideways  Esc: Close"


class DiffScreen(ModalScreen[None]):
    """``old`` on the left and ``new`` on the right; None for either means binary."""

    CSS = """
    DiffScreen {
        background: $background;
    }
    #diff-screen {
        width: 100%;
        height: 100%;
    }
    #diff-header {
        height: 1;
        padding: 0 1;
        background: $panel;
        text-style: bold;
    }
    #diff-labels {
        height: 1;
        color: $text-muted;
    }
    #diff-labels Static {
        width: 1fr;
        padding: 0 1;
    }
    #diff-message {
        height: 1fr;
        content-align: center middle;
        color: $text-muted;
    }
    #diff-hint {
        height: 1;
        padding: 0 1;
        color: $text-muted;
    }
    """

    def __init__(
        self,
        title: str,
        old: str | None,
        new: str | None,
        *,
        old_label: str = "Before",
        new_label: str = "After",
    ) -> None:
        super().__init__()
        self.diff_title = title
        self.old_label = old_label
        self.new_label = new_label
        self.message: str | None = None
        self.model: SideBySide | None = None
        self.header_text = ""
        if old is None or new is None:
            self.message = "Binary file"
        elif len(old) > COMPARE_LIMIT or len(new) > COMPARE_LIMIT:
            self.message = "File too large to compare"
        else:
            self.model = build_rows(old, new)
        self.header_text = self._header()

    def compose(self) -> ComposeResult:
        with Vertical(id="diff-screen"):
            yield Static(self.header_text, id="diff-header", markup=False)
            with Horizontal(id="diff-labels"):
                yield Static(self.old_label, markup=False)
                yield Static(self.new_label, markup=False)
            if self.model is not None:
                yield SideBySideView(self.model, id="diff-view")
            else:
                yield Static(self.message or "", id="diff-message")
            yield Static(HINT, id="diff-hint")

    def _header(self, index: int = -1) -> str:
        if self.model is None:
            return f"{self.diff_title} · {self.message}"
        total = len(self.model.changes)
        if not total:
            return f"{self.diff_title} · No differences"
        counted = f"change {index + 1}/{total}" if index >= 0 else f"{total} changes"
        return f"{self.diff_title} · {counted}"

    def on_mount(self) -> None:
        if self.model is not None:
            self.query_one(SideBySideView).focus()

    def on_side_by_side_view_change_changed(self, message: SideBySideView.ChangeChanged) -> None:
        self.header_text = self._header(message.index)
        self.query_one("#diff-header", Static).update(self.header_text)

    def on_key(self, event: events.Key) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
