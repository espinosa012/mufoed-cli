"""Save/Discard/Cancel confirmation modal."""

from __future__ import annotations

from typing import Literal

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from vg_notebook.editing.keys import KeyEnum

DirtyChoice = Literal["save", "discard", "cancel"]
"""Answer of :class:`SaveDiscardCancelModal`."""


class SaveDiscardCancelModal(ModalScreen[DirtyChoice]):
    """Modal for confirming save/discard/cancel operations."""

    CSS = """
    SaveDiscardCancelModal {
        align: center middle;
    }
    """

    def __init__(self, filename: str):
        """Initialize the modal.

        Args:
            filename: Name of the file being saved/discarded
        """
        super().__init__()
        self.filename = filename

    def compose(self) -> ComposeResult:
        with Vertical(id="save-modal"):
            yield Static(f"Save changes to '{self.filename}' before closing?", id="save-question")
            with Horizontal(id="save-actions"):
                yield Button("Yes", id="save", variant="default")
                yield Button("No", id="discard", variant="default")

    def on_mount(self) -> None:
        self.query_one("#save", Button).focus()

    def _answer(self, result: DirtyChoice) -> None:
        self.dismiss(result)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self._answer("save")
        elif event.button.id == "discard":
            self._answer("discard")
        else:
            self._answer("cancel")

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self._answer("cancel")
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
