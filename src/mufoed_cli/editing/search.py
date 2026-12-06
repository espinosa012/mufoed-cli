"""Plain-text search over document lines (no Textual): find, replace and go-to parsing."""

from __future__ import annotations

import re
from collections.abc import Sequence

Location = tuple[int, int]
"""``(row, column)``, both 0-based, as in Textual's ``TextArea``."""

Match = tuple[Location, Location]
"""``(start, end)`` of one match, on a single line."""


def _pattern(query: str, case_sensitive: bool) -> re.Pattern[str]:
    # Escaped literal + IGNORECASE keeps exact offsets (lower()/casefold() may change lengths).
    return re.compile(re.escape(query), 0 if case_sensitive else re.IGNORECASE)


def find_matches(lines: Sequence[str], query: str, *, case_sensitive: bool) -> list[Match]:
    """Every non-overlapping occurrence of ``query``, in document order."""
    if not query:
        return []
    pattern = _pattern(query, case_sensitive)
    return [
        ((row, found.start()), (row, found.end()))
        for row, line in enumerate(lines)
        for found in pattern.finditer(line)
    ]


def match_at_or_after(matches: Sequence[Match], location: Location) -> int | None:
    """Index of the first match starting at or after ``location`` (wrapping to the first)."""
    if not matches:
        return None
    for index, (start, _end) in enumerate(matches):
        if start >= location:
            return index
    return 0


def match_before(matches: Sequence[Match], location: Location) -> int | None:
    """Index of the last match starting before ``location`` (wrapping to the last)."""
    if not matches:
        return None
    for index in range(len(matches) - 1, -1, -1):
        if matches[index][0] < location:
            return index
    return len(matches) - 1


def replace_all(
    lines: Sequence[str], query: str, replacement: str, *, case_sensitive: bool
) -> tuple[str, int]:
    """The text (lines joined with ``\\n``) with every match replaced, and how many there were."""
    if not query:
        return "\n".join(lines), 0
    pattern = _pattern(query, case_sensitive)
    total = 0
    result: list[str] = []
    for line in lines:
        # A function replacement keeps backslashes in ``replacement`` literal.
        new_line, count = pattern.subn(lambda _m: replacement, line)
        result.append(new_line)
        total += count
    return "\n".join(result), total


_GOTO = re.compile(r"\s*(\d+)\s*(?::\s*(\d+)\s*)?")


def parse_goto(raw: str) -> tuple[int, int | None] | None:
    """``"120"`` → ``(120, None)``, ``"120:3"`` → ``(120, 3)`` (1-based); None if invalid."""
    found = _GOTO.fullmatch(raw)
    if found is None:
        return None
    line = int(found.group(1))
    column = int(found.group(2)) if found.group(2) is not None else None
    if line < 1 or (column is not None and column < 1):
        return None
    return line, column
