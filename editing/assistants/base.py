"""Base class for language-specific editing assistants."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from textual import events
    from textual.widgets import TextArea


class EditingAssistant:
    """Base class for language-specific editing assistance."""

    def __init__(self, editor: TextArea):
        """Initialize assistant with reference to editor widget."""
        self.editor = editor

    async def handle_key(self, event: events.Key) -> bool:
        """
        Handle a key event for this language.

        Returns True if the event was handled and should be stopped,
        False to let default handling continue.
        """
        return False

    def get_line_at_cursor(self) -> str:
        """Get the current line content."""
        row, _ = self.editor.cursor_location
        return self.editor.document.get_line(row)

    def replace_text(
        self,
        text: str,
        start: tuple[int, int],
        end: tuple[int, int],
    ) -> None:
        """Replace text in the editor."""
        self.editor.replace(
            text,
            start,
            end,
            maintain_selection_offset=False,
        )

    def get_cursor_position(self) -> tuple[int, int]:
        """Get current cursor (row, col)."""
        return self.editor.cursor_location

    def set_cursor_position(self, row: int, col: int) -> None:
        """Set cursor to (row, col)."""
        self.editor.cursor_location = (row, col)

    def get_selection(self):
        """Get current selection start and end."""
        return self.editor.selection

    def set_selection(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
    ) -> None:
        """Set selection range."""
        Selection = type(self.editor.selection)
        self.editor.selection = Selection(start, end)
