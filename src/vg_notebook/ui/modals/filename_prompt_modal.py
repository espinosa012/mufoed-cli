"""Filename prompt for "save" of untitled tabs and "save as"."""

from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from vg_notebook.editing.keys import KeyEnum

from .path_completer import PathCompleterInput


class FilenamePromptModal(ModalScreen[str | None]):
    """Ask for a file name; dismisses with the typed text, or None on Esc.

    Tab completes directories relative to ``root`` (see ``PathCompleterInput``).
    """

    CSS = """
    FilenamePromptModal {
        align: center middle;
    }
    #filename-modal {
        width: 60;
        max-width: 95%;
        height: auto;
        padding: 0 1;
        border: round $primary;
        background: $surface;
    }
    .modal-title {
        width: 100%;
        height: 1;
    }
    .hint-text {
        width: 100%;
        height: 1;
        color: $text-muted;
    }
    """

    def __init__(
        self,
        *,
        root: Path,
        initial: str = "",
        placeholder: str = "",
        title: str = "Save As",
        hint: str = "Enter: Save | Tab: complete folder | Esc: Cancel",
    ) -> None:
        super().__init__()
        self.root = root
        self.initial = initial
        self.placeholder = placeholder
        self.title_text = title
        self.hint = hint

    def compose(self) -> ComposeResult:
        with Vertical(id="filename-modal"):
            yield Static(self.title_text, classes="modal-title")
            yield PathCompleterInput(
                root=self.root,
                value=self.initial,
                placeholder=self.placeholder,
                id="filename-input",
            )
            yield Static(self.hint, classes="hint-text")

    def on_mount(self) -> None:
        self.query_one("#filename-input", PathCompleterInput).focus()

    @property
    def value(self) -> str:
        return self.query_one("#filename-input", PathCompleterInput).value

    def submit(self, raw: str) -> None:
        """Dismiss with ``raw`` if it is not blank; otherwise warn and stay open."""
        name = raw.strip()
        if not name:
            self.app.notify("Filename is required", severity="warning")
            return
        self.dismiss(name)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.submit(event.value)

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
