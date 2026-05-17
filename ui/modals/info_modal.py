"""Information/alert modal."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static


class InfoModal(ModalScreen):
    """Modal for displaying information or alerts to the user."""

    CSS = """
    Screen {
        align: center middle;
    }
    #info-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #info-modal Button {
        width: 1fr;
        margin-top: 1;
    }
    """

    def __init__(self, message: str):
        """Initialize the modal.
        
        Args:
            message: Message to display
        """
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="info-modal"):
            yield Static(self.message, id="info-message")
            yield Button("OK", id="ok", variant="default")

    def on_mount(self) -> None:
        self.query_one("#ok", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "ok":
            self.app.pop_screen()

    def on_key(self, event) -> None:
        if event.key in {"escape", "enter"}:
            event.stop()
            event.prevent_default()
            self.app.pop_screen()
