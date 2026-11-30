"""One-line text prompt (for example, a commit message)."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

from vg_notebook.editing.keys import KeyEnum


class TextPromptModal(ModalScreen[str | None]):
    """Ask for a line of text; dismisses with it (stripped), or None on Esc.

    A blank answer warns with ``required`` and keeps the dialog open.
    """

    CSS = """
    TextPromptModal {
        align: center middle;
    }
    #text-prompt-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 0 1;
        border: round $primary;
        background: $surface;
    }
    #text-prompt-modal .modal-title {
        width: 100%;
        height: 1;
    }
    #text-prompt-modal .hint-text {
        width: 100%;
        height: 1;
        color: $text-muted;
    }
    """

    def __init__(
        self,
        title: str,
        *,
        placeholder: str = "",
        hint: str = "Enter: OK | Esc: Cancel",
        required: str = "A value is required",
    ) -> None:
        super().__init__()
        self.title_text = title
        self.placeholder = placeholder
        self.hint = hint
        self.required = required

    def compose(self) -> ComposeResult:
        with Vertical(id="text-prompt-modal"):
            yield Static(self.title_text, classes="modal-title")
            yield Input(placeholder=self.placeholder, id="text-prompt-input")
            yield Static(self.hint, classes="hint-text")

    def on_mount(self) -> None:
        self.query_one("#text-prompt-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        text = event.value.strip()
        if not text:
            self.app.notify(self.required, severity="warning")
            return
        self.dismiss(text)

    def on_key(self, event) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)
