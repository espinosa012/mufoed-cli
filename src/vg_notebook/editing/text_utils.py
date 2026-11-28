"""Text manipulation utilities."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from textual import events

_KEY_NAME_TO_CHAR = {
    "quotation_mark": '"',
    "apostrophe": "'",
    "grave_accent": "`",
    "dead_grave": "`",
    "dead_grave_accent": "`",
}


class TextUtils:
    """Common text manipulation utilities used across editing assistants."""

    @staticmethod
    def line_indent(line: str) -> str:
        """Extract leading whitespace from a line."""
        match = re.match(r"^\s*", line)
        return match.group(0) if match else ""

    @staticmethod
    def advance_location(
        start: tuple[int, int],
        text: str,
    ) -> tuple[int, int]:
        """Compute the cursor location after inserting text at start position."""
        row, col = start
        if not text:
            return row, col
        parts = text.split("\n")
        if len(parts) == 1:
            return row, col + len(parts[0])
        return row + len(parts) - 1, len(parts[-1])

    @staticmethod
    def ordered_locations(
        loc_a: tuple[int, int],
        loc_b: tuple[int, int],
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Return two locations in document order (smaller first)."""
        if loc_a <= loc_b:
            return loc_a, loc_b
        return loc_b, loc_a

    @staticmethod
    def typed_char(event: events.Key) -> str | None:
        """The character a key event types, including dead/named keys.

        Union of the rules the assistants used to implement separately: the
        combining grave accent and any ``*grave*`` key name type a backtick;
        ``quotation_mark`` / ``apostrophe`` type quotes.
        """
        if event.character is not None:
            return "`" if event.character == "\u0300" else event.character
        if len(event.key) == 1:
            return event.key
        mapped = _KEY_NAME_TO_CHAR.get(event.key)
        if mapped is not None:
            return mapped
        return "`" if "grave" in event.key.lower() else None
