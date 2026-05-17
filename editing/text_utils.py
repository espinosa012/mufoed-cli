"""Text manipulation utilities."""

from __future__ import annotations

import re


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
            return (row, col)
        parts = text.split("\n")
        if len(parts) == 1:
            return (row, col + len(parts[0]))
        return (row + len(parts) - 1, len(parts[-1]))

    @staticmethod
    def ordered_locations(
        loc_a: tuple[int, int],
        loc_b: tuple[int, int],
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Return two locations in document order (smaller first)."""
        if loc_a <= loc_b:
            return loc_a, loc_b
        return loc_b, loc_a
