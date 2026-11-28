"""Auto-closing pairs assistant for brackets, quotes, etc."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vg_notebook.editing.assistants.base import EditingAssistant
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_utils import TextUtils

if TYPE_CHECKING:
    from textual import events
    from textual.widgets import TextArea


CLOSING_CHARS = frozenset({")", "]", "}", '"', "'"})
QUOTES = frozenset({'"', "'"})


class PairsAssistant(EditingAssistant):
    """Auto-closing pairs: insert, wrap, skip the closer and delete empty pairs.

    ``pairs`` is the set of openers that auto-close for the current language
    (see ``vg_notebook.editing.languages``).
    """

    AUTO_CLOSE_PAIRS = {
        "(": ")",
        "[": "]",
        "{": "}",
        '"': '"',
        "'": "'",
    }

    def __init__(self, editor: TextArea, pairs: frozenset[str] | None = None):
        super().__init__(editor)
        self.pairs: frozenset[str] = (
            frozenset(self.AUTO_CLOSE_PAIRS) if pairs is None else frozenset(pairs)
        )

    async def handle_key(self, event: events.Key) -> bool:
        """Handle auto-pair insertion, skipping and deletion."""
        if event.key == KeyEnum.BACKSPACE:
            return await self._handle_backspace_in_pair(event)

        typed_char = TextUtils.typed_char(event)
        if typed_char is None:
            return False

        start, end = self.get_selection()
        if start != end:
            if typed_char in self.pairs:
                return await self._wrap_selection(event, typed_char)
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        # Typing the closer that is already to the right moves over it (B7)
        if typed_char in CLOSING_CHARS and col < len(line) and line[col] == typed_char:
            event.stop()
            event.prevent_default()
            self.editor.action_cursor_right()
            return True

        if typed_char not in self.pairs:
            return False
        # A quote right after a letter or digit is an apostrophe / suffix, not an opener
        if typed_char in QUOTES and col > 0 and line[col - 1].isalnum():
            return False
        return await self._insert_auto_pair(event, typed_char)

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
        self.wrap_selection(start, end, opening)
        return True

    def wrap_selection(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        opening: str,
        closing: str | None = None,
    ) -> None:
        """Surround the text between ``start`` and ``end`` and keep it selected."""
        ordered_start, ordered_end = TextUtils.ordered_locations(start, end)
        selected_text = self.editor.get_text_range(ordered_start, ordered_end)
        if closing is None:
            closing = self.AUTO_CLOSE_PAIRS[opening]
        self.replace_text(opening + selected_text + closing, ordered_start, ordered_end)
        new_start = TextUtils.advance_location(ordered_start, opening)
        new_end = TextUtils.advance_location(new_start, selected_text)
        self.set_selection(new_start, new_end)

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
