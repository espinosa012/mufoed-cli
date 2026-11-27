"""Markdown editing assistant with list continuation and fence expansion."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from vg_notebook.editing.assistants.base import EditingAssistant
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_utils import TextUtils

if TYPE_CHECKING:
    from textual import events


class MarkdownAssistant(EditingAssistant):
    """Provides Markdown-specific editing assistance."""

    KEY_TO_CHAR_FALLBACK = {
        "grave_accent": "`",
        "dead_grave": "`",
        "dead_grave_accent": "`",
    }

    async def handle_key(self, event: events.Key) -> bool:
        """Handle Markdown-specific key events."""
        typed_char = self.get_typed_char(event)

        # Handle triple-backtick expansion to code fence
        if typed_char == "`":
            if await self._handle_fence_expansion(event):
                return True

            # Handle dead key that doesn't provide character
            if event.character is None:
                event.stop()
                event.prevent_default()
                start, end = self.get_selection()
                self.replace_text("`", start, end)
                return True

        # Handle Enter for list continuation or exit
        if event.key == KeyEnum.ENTER:
            if await self._handle_list_continuation(event):
                return True

        return False

    async def _handle_fence_expansion(self, event: events.Key) -> bool:
        """Expand `` + ` to ```\\n\\n```."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, col = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        if self.should_expand_fence(line, col):
            event.stop()
            event.prevent_default()
            indent = TextUtils.line_indent(line)
            self._insert_fence_block(row, col, indent)
            return True

        return False

    async def _handle_list_continuation(self, event: events.Key) -> bool:
        """Continue list or exit empty list item."""
        start, end = self.get_selection()
        if start != end:
            return False

        row, _ = self.get_cursor_position()
        line = self.editor.document.get_line(row)

        # Exit empty list item
        if self.is_empty_list_item(line):
            event.stop()
            event.prevent_default()
            self.replace_text("", (row, 0), (row, len(line)))
            self.set_cursor_position(row, 0)
            return True

        # Continue list
        continuation = self.get_list_continuation(line)
        if continuation is not None:
            event.stop()
            event.prevent_default()
            self.replace_text("\n" + continuation, start, end)
            return True

        return False

    @staticmethod
    def should_expand_fence(line: str, col: int) -> bool:
        """Check if cursor is after `` and should expand to code fence."""
        if col < 2:
            return False
        if line[col - 2 : col] != "``":
            return False
        before = line[: col - 2]
        after = line[col:]
        if before.strip() != "":
            return False
        if after.strip() != "":
            return False
        return True

    def _insert_fence_block(self, row: int, col: int, indent: str) -> None:
        """Insert code fence block with cursor on middle line."""
        self.replace_text(
            "`\n" + indent + "\n" + indent + "```",
            (row, col),
            (row, col),
        )
        self.set_cursor_position(row + 1, len(indent))

    @staticmethod
    def get_list_continuation(line: str) -> str | None:
        """Get continuation prefix for list item, or None if not a list."""
        # Unordered list (-, *, +)
        unordered = re.match(r"^(\s*)([-*+])\s+", line)
        if unordered:
            indent, marker = unordered.groups()
            return f"{indent}{marker} "

        # Ordered list (1., 2), etc.)
        ordered = re.match(r"^(\s*)(\d+)([.)])\s+", line)
        if ordered:
            indent, number_text, separator = ordered.groups()
            return f"{indent}{int(number_text) + 1}{separator} "

        return None

    @staticmethod
    def is_empty_list_item(line: str) -> bool:
        """Check if line is an empty list item (marker + space only)."""
        if re.match(r"^\s*[-*+]\s*$", line):
            return True
        if re.match(r"^\s*\d+[.)]\s*$", line):
            return True
        return False

    def get_typed_char(self, event: events.Key) -> str | None:
        """Extract typed character, handling dead keys."""
        if event.character is not None:
            # Combining grave accent -> backtick
            if event.character == "\u0300":
                return "`"
            return event.character

        if len(event.key) == 1:
            return event.key

        mapped = self.KEY_TO_CHAR_FALLBACK.get(event.key)
        if mapped is not None:
            return mapped

        # Fallback for any grave-like key
        lowered = event.key.lower()
        if "grave" in lowered:
            return "`"

        return None
