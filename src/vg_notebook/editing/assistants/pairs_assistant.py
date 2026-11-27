"""Auto-closing pairs assistant for brackets, quotes, etc."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vg_notebook.editing.assistants.base import EditingAssistant
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_utils import TextUtils

if TYPE_CHECKING:
    from textual import events


class PairsAssistant(EditingAssistant):
    """Handles auto-closing of brackets, quotes, and parentheses."""

    AUTO_CLOSE_PAIRS = {
        "(": ")",
        "[": "]",
        "{": "}",
        '"': '"',
        "'": "'",
    }

    async def handle_key(self, event: events.Key) -> bool:
        """Handle auto-pair insertion and deletion."""
        # Handle backspace to delete empty pairs
        if event.key == KeyEnum.BACKSPACE:
            return await self._handle_backspace_in_pair(event)

        # Handle opening char when text is selected - wrap selection
        typed_char = self._get_typed_char(event)
        if typed_char in self.AUTO_CLOSE_PAIRS:
            start, end = self.get_selection()
            if start != end:
                return await self._wrap_selection(event, typed_char)

        # Handle opening char with no selection - insert pair
        if typed_char in self.AUTO_CLOSE_PAIRS:
            start, end = self.get_selection()
            if start == end:
                return await self._insert_auto_pair(event, typed_char)

        return False

    async def _handle_backspace_in_pair(self, event: events.Key) -> bool:
        """Delete both opening and closing char if cursor is between empty pair."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        if self.should_delete_empty_pair(line, col):
            event.stop()
            event.prevent_default()
            self.replace_text("", (row, col - 1), (row, col + 1))
            self.set_cursor_position(row, col - 1)
            return True

        return False

    async def _wrap_selection(self, event: events.Key, opening: str) -> bool:
        """Wrap selected text with opening and closing pair."""
        event.stop()
        event.prevent_default()

        start, end = self.get_selection()
        ordered_start, ordered_end = TextUtils.ordered_locations(start, end)
        selected_text = self.editor.get_text_range(ordered_start, ordered_end)
        closing = self.AUTO_CLOSE_PAIRS[opening]

        self.replace_text(
            opening + selected_text + closing,
            ordered_start,
            ordered_end,
        )

        new_start = TextUtils.advance_location(ordered_start, opening)
        new_end = TextUtils.advance_location(new_start, selected_text)
        self.set_selection(new_start, new_end)
        return True

    async def _insert_auto_pair(self, event: events.Key, opening: str) -> bool:
        """Insert both opening and closing char, cursor between them."""
        event.stop()
        event.prevent_default()

        start, end = self.get_selection()
        closing = self.AUTO_CLOSE_PAIRS[opening]

        self.replace_text(opening + closing, start, end)
        self.editor.action_cursor_left()
        return True

    def should_delete_empty_pair(self, line: str, col: int) -> bool:
        """Check if cursor is between an empty pair like () or {}."""
        if col <= 0 or col >= len(line):
            return False
        opening = line[col - 1]
        closing = line[col]
        expected_closing = self.AUTO_CLOSE_PAIRS.get(opening)
        return expected_closing == closing

    @staticmethod
    def _get_typed_char(event: events.Key) -> str | None:
        """Extract the actual character typed from key event."""
        if event.character is not None:
            return event.character
        if len(event.key) == 1:
            return event.key
        return None
