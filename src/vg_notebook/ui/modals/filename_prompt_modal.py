"""Filename prompt modal for saving new files."""

from __future__ import annotations

from collections.abc import Callable

from textual.app import ComposeResult
from textual.containers import Container
from textual.message import Message
from textual.widgets import Static

from vg_notebook.editing.keys import KeyEnum

from .path_completer import PathCompleterInput


class FilenamePromptModal(Container):
    """Modal for prompting user to enter a filename with path autocomplete."""

    class Submit(Message):
        """Posted when the user submits a filename."""

        def __init__(self, value: str) -> None:
            self.value = value
            super().__init__()

    CSS = """
    FilenamePromptModal {
        align: center middle;
        width: 50;
        height: auto;
        background: $surface;
        border: solid $primary;
        padding: 0;
        border-radius: 1;
    }
    .modal-title {
        width: 100%;
        height: 1;
        margin: 0;
    }
    #filename-input {
        height: 3;
    }
    .hint-text {
        width: 100%;
        height: 1;
        margin: 0;
    }
    """

    def __init__(self, default_name: str, callback: Callable[[str | None], None]):
        super().__init__()
        self.default_name = default_name
        self._callback = callback

    def compose(self) -> ComposeResult:
        yield Static("Save As", classes="modal-title")
        yield PathCompleterInput(
            value="./",
            placeholder=self.default_name,
            id="filename-input",
        )
        yield Static("Enter: Save | Esc: Cancel", classes="hint-text")

    def on_mount(self) -> None:
        self.query_one("#filename-input", PathCompleterInput).focus()

    def _submit(self) -> None:
        name = self.query_one("#filename-input", PathCompleterInput).value.strip()
        if not name:
            self.app.notify("Filename is required", severity="warning")
            return
        self._callback(name)
        self.remove()

    def on_input_submitted(self, event) -> None:
        event.stop()
        self._submit()

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            self._callback(None)
            self.remove()
