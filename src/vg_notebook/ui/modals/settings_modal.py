"""Settings configuration modal."""

from __future__ import annotations

from collections.abc import Callable

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static

from vg_notebook.editing.keys import KeyEnum

TAB_ESCAPE = "\\t"
"""How a tab delimiter is shown in, and typed into, the settings dialog."""


def display_delimiter(delimiter: str) -> str:
    """Render a delimiter for the settings input (a tab is shown as ``\\t``)."""
    return TAB_ESCAPE if delimiter == "\t" else delimiter


def parse_delimiter(raw: str) -> str:
    """Interpret settings input: ``\\t`` means tab, other values are stripped."""
    stripped = raw.strip()
    return "\t" if stripped == TAB_ESCAPE else stripped


class SettingsModal(ModalScreen):
    """Modal for configuring application settings."""

    CSS = """
    Screen {
        align: center middle;
    }
    #settings-modal {
        width: 60;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #settings-title {
        margin-bottom: 1;
    }
    #settings-fields {
        height: auto;
    }
    #csv-delimiter {
        width: 10;
    }
    #settings-actions {
        height: auto;
        margin-top: 1;
    }
    #settings-actions Button {
        width: 1fr;
        margin-right: 1;
    }
    """

    def __init__(self, delimiter: str, callback: Callable[[str], None]):
        """Initialize the modal.

        Args:
            delimiter: Current CSV delimiter
            callback: Function to call with new delimiter value
        """
        super().__init__()
        self._delimiter = delimiter
        self._callback = callback

    def compose(self) -> ComposeResult:
        with Vertical(id="settings-modal"):
            yield Static("Settings", id="settings-title")
            with Vertical(id="settings-fields"):
                yield Static("CSV delimiter:")
                yield Input(value=display_delimiter(self._delimiter), id="csv-delimiter")
            with Horizontal(id="settings-actions"):
                yield Button("Save", id="save-settings", variant="default")
                yield Button("Cancel", id="cancel-settings", variant="default")

    def on_mount(self) -> None:
        self.query_one("#csv-delimiter", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save-settings":
            raw = self.query_one("#csv-delimiter", Input).value
            self._callback(raw)
            return
        self.app.pop_screen()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        raw = self.query_one("#csv-delimiter", Input).value
        self._callback(raw)

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.app.pop_screen()
