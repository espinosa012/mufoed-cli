"""Go-to-line dialog: dismisses with ``(line, column)`` (1-based, column optional) or None."""

from __future__ import annotations

from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.search import parse_goto

GotoResult = tuple[int, int | None]


class GotoLineModal(ModalScreen[GotoResult | None]):
    """Ask for ``<line>`` or ``<line>:<column>``; invalid input keeps the dialog open."""

    CSS = """
    GotoLineModal {
        align: center middle;
    }
    #goto-modal {
        width: 44;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #goto-error {
        color: $error;
        height: auto;
    }
    """

    def __init__(self, max_line: int, *, noun: str = "line") -> None:
        """Initialize the dialog.

        Args:
            max_line: Highest valid line (or row), at least 1
            noun: What is being chosen, for the title ("line" or "row")
        """
        super().__init__()
        self._max_line = max(max_line, 1)
        self._noun = noun

    def compose(self) -> ComposeResult:
        with Vertical(id="goto-modal"):
            yield Static(f"Go to {self._noun} (1-{self._max_line})", id="goto-title")
            yield Input(placeholder="line or line:column", id="goto-input")
            yield Static("", id="goto-error")

    def on_mount(self) -> None:
        self.query_one("#goto-input", Input).focus()

    def submit(self, raw: str) -> None:
        """Dismiss with the parsed location, or show an error and stay open."""
        parsed = parse_goto(raw)
        error = ""
        if parsed is None:
            error = "Write a number, or line:column"
        elif parsed[0] > self._max_line:
            error = f"There are only {self._max_line} {self._noun}s"
        if error:
            self.query_one("#goto-error", Static).update(error)
            return
        self.dismiss(parsed)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.submit(event.value)

    def on_key(self, event: events.Key) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
