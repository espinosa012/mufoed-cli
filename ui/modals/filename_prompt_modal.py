"""Filename prompt modal for saving new files."""

from __future__ import annotations
from typing import Callable

from textual.app import ComposeResult
from textual.screen import ModalScreen
from textual.widgets import Input

from .path_completer import PathCompleter


class FilenamePromptModal(ModalScreen):
    """Modal for prompting user to enter a filename."""

    CSS = """
    Screen {
        align: center middle;
    }
    #filename-input {
        width: 60;
        max-width: 90%;
    }
    """

    def __init__(self, default_name: str, callback: Callable[[str | None], None]):
        """Initialize the modal.

        Args:
            default_name: Default filename to show
            callback: Function to call with filename (or None if cancelled)
        """
        super().__init__()
        self.default_name = default_name
        self._callback = callback

    def compose(self) -> ComposeResult:
        yield Input(
            value=self.default_name,
            placeholder="path/to/file.txt",
            id="filename-input",
            suggester=PathCompleter(),
        )

    def on_mount(self) -> None:
        self.query_one("#filename-input", Input).focus()

    def _submit(self) -> None:
        name = self.query_one("#filename-input", Input).value.strip()
        if not name:
            self.app.notify("Filename is required", severity="warning")
            return
        self._callback(name)
        self.app.pop_screen()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self._submit()

    def on_key(self, event) -> None:
        if event.key == "escape":
            event.stop()
            event.prevent_default()
            self._callback(None)
            self.app.pop_screen()
