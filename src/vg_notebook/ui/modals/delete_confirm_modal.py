"""Delete confirmation modal."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from vg_notebook.editing.keys import KeyEnum


class DeleteConfirmModal(ModalScreen):
    """Modal for confirming file/directory deletion."""

    CSS = """
    Screen {
        align: center middle;
    }
    #delete-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #delete-actions {
        height: auto;
        margin-top: 1;
    }
    #delete-actions Button {
        width: 1fr;
        margin-right: 1;
    }
    """

    def __init__(
        self,
        path: Path,
        callback: Callable[[bool], None],
        dirty_names: list[str] | None = None,
    ):
        """Initialize the modal.

        Args:
            path: Path to be deleted
            callback: Function to call with confirmation result
        """
        super().__init__()
        self.path = path
        self._callback = callback
        self.dirty_names = list(dirty_names or [])

    def compose(self) -> ComposeResult:
        with Vertical(id="delete-modal"):
            yield Button(
                f"Delete '{self.path.name}'?", id="delete-title", variant="default", disabled=True
            )
            if self.dirty_names:
                yield Static(
                    f"Unsaved changes in: {', '.join(self.dirty_names)}", id="delete-unsaved"
                )
            with Horizontal(id="delete-actions"):
                yield Button("Yes", id="confirm-delete", variant="default")
                yield Button("No", id="cancel-delete", variant="default")

    def on_mount(self) -> None:
        self.query_one("#confirm-delete", Button).focus()

    def _answer(self, confirmed: bool) -> None:
        # Close first: the callback may push another modal (permanent delete).
        self.app.pop_screen()
        self._callback(confirmed)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self._answer(event.button.id == "confirm-delete")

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
