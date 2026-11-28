"""JSON editing assistant with smart key/value assistance."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from vg_notebook.editing.assistants.base import EditingAssistant
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_utils import TextUtils

if TYPE_CHECKING:
    from textual import events


class JsonAssistant(EditingAssistant):
    """Provides JSON-specific editing assistance."""

    KEY_TO_CHAR_FALLBACK = {
        "quotation_mark": '"',
        "apostrophe": "'",
    }

    async def handle_key(self, event: events.Key) -> bool:
        """Handle JSON-specific key events."""
        typed_char = self.get_typed_char(event)

        # Wrap a selection with quotes (adding ": " for keys) before anything else
        if typed_char in {'"', "'"}:
            start, end = self.get_selection()
            if start != end:
                ordered_start, ordered_end = TextUtils.ordered_locations(start, end)
                selected_text = self.editor.get_text_range(ordered_start, ordered_end)
                handled, _, _ = await self.handle_wrap_selection(
                    event, typed_char, ordered_start, ordered_end, selected_text
                )
                if handled:
                    return True

        # Handle block expansion for { and [
        if typed_char in {"{", "["}:  # TODO: convertir el set en un miembro de la clase
            if await self._handle_block_insertion(event, typed_char):
                return True

        # Handle quote insertion with colon
        if typed_char in {'"', "'"}:  # TODO: convertir el set en un miembro de la clase
            if await self._handle_quote_insertion(event, typed_char):
                return True

        # Handle Enter to add trailing comma
        if event.key == KeyEnum.ENTER:
            if await self._handle_enter_with_comma(event):
                return True

        return False

    async def handle_wrap_selection(
        self,
        event: events.Key,
        typed_char: str,
        ordered_start: tuple[int, int],
        ordered_end: tuple[int, int],
        selected_text: str,
    ) -> tuple[bool, tuple[int, int] | None, tuple[int, int] | None]:
        """
        Handle wrapping selection with quotes in JSON context.

        Returns (handled, new_start, new_end).
        If handled=True, the wrapping has been done and colon inserted if needed.
        """
        if typed_char not in {'"', "'"}:
            return False, None, None

        if ordered_start[0] != ordered_end[0]:
            return False, None, None

        event.stop()
        event.prevent_default()

        row = ordered_start[0]
        line = self.editor.document.get_line(row)

        should_insert_colon = self.should_insert_colon_after_wrapped_selection(
            line,
            ordered_start[1],
            ordered_end[1],
            typed_char,
        )

        # Perform the wrapping
        self.replace_text(
            typed_char + selected_text + typed_char,
            ordered_start,
            ordered_end,
        )

        # Insert colon if this was a key
        if should_insert_colon:
            after_closing_col = ordered_start[1] + len(selected_text) + 2
            self.insert_colon_after_key(row, after_closing_col)

        # Set new selection (inside the quotes)
        new_start = (row, ordered_start[1] + 1)
        new_end = (row, ordered_start[1] + 1 + len(selected_text))
        self.set_selection(new_start, new_end)

        return True, new_start, new_end

    async def _handle_block_insertion(
        self,
        event: events.Key,
        opening: str,
    ) -> bool:
        """Insert { } or [ ] with inner indentation."""
        start, end = self.get_selection()
        if start != end:
            return False

        event.stop()
        event.prevent_default()

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)
        base_indent, inner_indent = self.get_block_indentation(line)
        closing_char = "}" if opening == "{" else "]"

        self.replace_text(
            opening + "\n" + inner_indent + "\n" + base_indent + closing_char,
            start,
            end,
        )
        self.set_cursor_position(row + 1, len(inner_indent))
        return True

    async def _handle_quote_insertion(
        self,
        event: events.Key,
        quote_char: str,
    ) -> bool:
        """Handle quote insertion with smart colon insertion."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        # Insert key pair with colon in key context
        if self.should_insert_key_pair_with_colon(line, col, quote_char):
            event.stop()
            event.prevent_default()
            self.replace_text(
                quote_char + quote_char + ": ",
                (row, col),
                (row, col),
            )
            self.set_cursor_position(row, col + 1)
            return True

        # Skip over existing closing quote and maybe add colon
        if col < len(line) and line[col] == quote_char:
            event.stop()
            event.prevent_default()
            should_insert_colon = self.is_key_closing_quote(line, col, quote_char)
            self.editor.action_cursor_right()
            if should_insert_colon:
                current_row, current_col = self.get_cursor_position()
                self.insert_colon_after_key(current_row, current_col)
            return True

        # Manually close quote and add colon if in key context
        if self.should_insert_colon_on_manual_closing_quote(line, col, quote_char):
            event.stop()
            event.prevent_default()
            self.replace_text(
                quote_char + ": ",
                (row, col),
                (row, col),
            )
            return True

        return False

    async def _handle_enter_with_comma(self, event: events.Key) -> bool:
        """Add trailing comma when pressing Enter after a value."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        if self.should_insert_comma_on_enter(line, col):
            event.stop()
            event.prevent_default()
            indent = TextUtils.line_indent(line)
            self.replace_text(",\n" + indent, start, end)
            return True

        return False

    @staticmethod
    def get_block_indentation(line: str) -> tuple[str, str]:
        """Return (base_indent, inner_indent) for block expansion."""
        base_indent = TextUtils.line_indent(line)
        inner_indent = base_indent + " " * 4
        return base_indent, inner_indent

    def is_key_closing_quote(self, line: str, col: int, quote_char: str) -> bool:
        """Check if quote at col is closing a JSON key (needs colon after)."""
        if col < 0 or col >= len(line) or line[col] != quote_char:
            return False

        opening = line.rfind(quote_char, 0, col)
        if opening < 0:
            return False

        before_opening = line[:opening]
        if not self.json_prefix_allows_key(before_opening):
            return False

        between = line[opening + 1 : col]
        if quote_char in between:
            return False

        after_closing = line[col + 1 :]
        if ":" in after_closing:
            return False

        return True

    def insert_colon_after_key(self, row: int, col: int) -> None:
        """Insert ': ' after a JSON key if not already present."""
        line = self.editor.document.get_line(row)
        if col > len(line):
            return

        rest = line[col:]
        if re.match(r"^\s*:", rest):
            return

        self.replace_text(": ", (row, col), (row, col))

    def should_insert_colon_on_manual_closing_quote(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        """Check if manually typed closing quote should add colon."""
        opening = line.rfind(quote_char, 0, col)
        if opening < 0:
            return False

        before_opening = line[:opening]
        if not self.json_prefix_allows_key(before_opening):
            return False

        between = line[opening + 1 : col]
        if quote_char in between:
            return False

        after_cursor = line[col:]
        if ":" in after_cursor:
            return False

        return True

    def should_insert_key_pair_with_colon(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        """Check if quote should insert pair + colon (in key context)."""
        before_cursor = line[:col]
        if not self.json_prefix_allows_key(before_cursor):
            return False

        after_cursor = line[col:]
        if ":" in after_cursor:
            return False

        if col < len(line) and line[col] == quote_char:
            return False

        return True

    @staticmethod
    def json_prefix_allows_key(prefix: str) -> bool:
        """Check if prefix context allows a JSON key."""
        stripped = prefix.strip()
        if stripped == "":
            return True
        if stripped.endswith(","):
            return True
        if stripped.endswith("{"):
            return True
        return False

    @staticmethod
    def should_insert_comma_on_enter(line: str, col: int) -> bool:
        """Check if Enter should add trailing comma."""
        effective_line = line.rstrip()
        if col not in {len(line), len(effective_line)}:
            return False

        stripped = effective_line.strip()
        if not stripped:
            return False

        if stripped.endswith((",", "{", "[", "}", "]")):
            return False

        return True

    def should_insert_colon_after_wrapped_selection(
        self,
        line: str,
        start_col: int,
        end_col: int,
        quote_char: str,
    ) -> bool:
        """Check if wrapping selection with quotes should add colon."""
        before = line[:start_col]
        if not self.json_prefix_allows_key(before):
            return False

        selected = line[start_col:end_col]
        if not selected.strip():
            return False
        if quote_char in selected:
            return False

        after = line[end_col:]
        if ":" in after:
            return False

        return True

    @staticmethod
    def get_typed_char(event: events.Key) -> str | None:
        """Extract typed character from event."""
        if event.character is not None:
            return event.character
        if len(event.key) == 1:
            return event.key
        return JsonAssistant.KEY_TO_CHAR_FALLBACK.get(event.key)
