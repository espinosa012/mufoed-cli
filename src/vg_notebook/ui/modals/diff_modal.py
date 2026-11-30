"""Read-only, scrollable, coloured view of a diff."""

from __future__ import annotations

from rich.syntax import Syntax
from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Static

from vg_notebook.editing.keys import KeyEnum


class DiffModal(ModalScreen[None]):
    """Show ``text`` (a unified diff) under ``title``; Esc closes it."""

    CSS = """
    DiffModal {
        align: center middle;
    }
    #diff-modal {
        width: 90%;
        height: 85%;
        padding: 0 1;
        border: round $panel;
        background: $surface;
    }
    #diff-title {
        height: 1;
        margin-bottom: 1;
    }
    #diff-body {
        height: 1fr;
    }
    #diff-hint {
        height: 1;
        color: $text-muted;
    }
    """

    def __init__(self, title: str, text: str) -> None:
        super().__init__()
        self._title = title
        self.text = text

    def compose(self) -> ComposeResult:
        with Vertical(id="diff-modal"):
            yield Static(self._title, id="diff-title")
            with VerticalScroll(id="diff-body"):
                yield Static(Syntax(self.text, "diff", word_wrap=False), id="diff-text")
            yield Static("Esc: Close", id="diff-hint")

    def on_mount(self) -> None:
        self.query_one("#diff-body", VerticalScroll).focus()

    def on_key(self, event: events.Key) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
