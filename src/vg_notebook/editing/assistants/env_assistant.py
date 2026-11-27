"""ENV file editing assistant with auto-equals insertion."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from vg_notebook.editing.assistants.base import EditingAssistant
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_utils import TextUtils

if TYPE_CHECKING:
    from textual import events


class EnvAssistant(EditingAssistant):
    """Provides .env file editing assistance."""

    async def handle_key(self, event: events.Key) -> bool:
        """Handle ENV-specific key events."""
        typed_char = self.get_typed_char(event)

        # Handle Space to insert =
        if typed_char == " ":
            if await self._handle_space_to_equals(event):
                return True

        # Handle Enter to insert = before newline
        if event.key == KeyEnum.ENTER:
            if await self._handle_enter_with_equals(event):
                return True

        return False

    async def _handle_space_to_equals(self, event: events.Key) -> bool:
        """Replace space with = after a key name."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        if self.should_insert_equals_on_space(line, col):
            event.stop()
            event.prevent_default()
            self.replace_text("=", (row, col), (row, col))
            return True

        return False

    async def _handle_enter_with_equals(self, event: events.Key) -> bool:
        """Insert = before newline after a key name."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        if self.should_insert_equals_on_enter(line, col):
            event.stop()
            event.prevent_default()
            indent = TextUtils.line_indent(line)
            self.replace_text("=\n" + indent, start, end)
            return True

        return False

    def should_insert_equals_on_enter(self, line: str, col: int) -> bool:
        """Check if Enter should insert = before newline."""
        effective_line = line.rstrip()
        if col not in {len(line), len(effective_line)}:
            return False

        stripped = effective_line.strip()
        if not stripped or stripped.startswith("#"):
            return False

        if "=" in stripped:
            return False

        return self._is_valid_key_name(stripped)

    def should_insert_equals_on_space(self, line: str, col: int) -> bool:
        """Check if Space should be replaced with =."""
        effective_line = line.rstrip()
        if col != len(effective_line):
            return False

        stripped = effective_line.strip()
        if not stripped or stripped.startswith("#"):
            return False

        if "=" in stripped:
            return False

        return self._is_valid_key_name(stripped)

    @staticmethod
    def _is_valid_key_name(text: str) -> bool:
        """Check if text matches valid ENV key pattern."""
        return re.match(r"^(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*$", text) is not None

    @staticmethod
    def get_typed_char(event: events.Key) -> str | None:
        """Extract typed character from event."""
        if event.character is not None:
            return event.character
        if len(event.key) == 1:
            return event.key
        return None
