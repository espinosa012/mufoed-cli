"""Settings configuration modal."""

from __future__ import annotations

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


class SettingsModal(ModalScreen[str | None]):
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

    def __init__(self, delimiter: str):
        """Initialize the modal; dismisses with the new delimiter, or None on cancel.

        Args:
            delimiter: Current default CSV delimiter
        """
        super().__init__()
        self._delimiter = delimiter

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

    def submit(self, raw: str) -> None:
        """Validate ``raw`` and dismiss with the delimiter, or warn and stay open."""
        delimiter = parse_delimiter(raw)
        if len(delimiter) != 1:
            self.app.notify("CSV delimiter must be a single character", severity="warning")
            return
        self.dismiss(delimiter)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save-settings":
            self.submit(self.query_one("#csv-delimiter", Input).value)
            return
        self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.submit(self.query_one("#csv-delimiter", Input).value)

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
