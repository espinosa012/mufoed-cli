"""Generic Yes/No confirmation modal."""

from __future__ import annotations

from collections.abc import Callable

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from vg_notebook.editing.keys import KeyEnum


class ConfirmModal(ModalScreen):
    """Ask a Yes/No question. ``Esc`` answers No.

    The modal is closed *before* the callback runs, so the callback may open
    another modal.
    """

    CSS = """
    ConfirmModal {
        align: center middle;
    }
    #confirm-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #confirm-actions {
        height: auto;
        margin-top: 1;
    }
    #confirm-actions Button {
        width: 1fr;
        margin-right: 1;
    }
    """

    def __init__(self, message: str, callback: Callable[[bool], None]):
        super().__init__()
        self.message = message
        self._callback = callback

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm-modal"):
            yield Static(self.message, id="confirm-message")
            with Horizontal(id="confirm-actions"):
                yield Button("Yes", id="confirm-yes", variant="default")
                yield Button("No", id="confirm-no", variant="default")

    def on_mount(self) -> None:
        self.query_one("#confirm-no", Button).focus()

    def _answer(self, value: bool) -> None:
        self.app.pop_screen()
        self._callback(value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self._answer(event.button.id == "confirm-yes")

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self._answer(False)
            return
        if event.key in {"tab", "right", "down"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_next()
            return
        if event.key in {"shift+tab", "left", "up"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_previous()
