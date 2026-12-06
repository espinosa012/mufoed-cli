"""Side-by-side diff model: two texts aligned row by row (no Textual)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum

INLINE_LIMIT = 2000
"""Longest line whose changed characters are worked out (longer: the whole line)."""

_NEWLINE = re.compile(r"\r\n|\r|\n")

Spans = tuple[tuple[int, int], ...]


class RowKind(StrEnum):
    EQUAL = "equal"
    DELETED = "deleted"
    INSERTED = "inserted"
    MODIFIED = "modified"


@dataclass(frozen=True)
class DiffRow:
    """One row: the old line on the left, the new one on the right (None = a gap).

    Line numbers are 1-based; spans are the changed ``(start, end)`` character ranges
    of a modified line.
    """

    kind: RowKind
    left_number: int | None
    left: str | None
    right_number: int | None
    right: str | None
    left_spans: Spans = ()
    right_spans: Spans = ()


@dataclass(frozen=True)
class SideBySide:
    """The aligned rows and the index of the first row of every block of changes."""

    rows: tuple[DiffRow, ...]
    changes: tuple[int, ...]

    @property
    def identical(self) -> bool:
        return not self.changes


def split_lines(text: str) -> list[str]:
    """Lines of ``text`` without their ends (a final newline adds no empty line)."""
    if not text:
        return []
    lines = _NEWLINE.split(text)
    if lines[-1] == "":
        lines.pop()
    return lines


def inline_spans(old: str, new: str) -> tuple[Spans, Spans]:
    """The character ranges that differ between two versions of a line."""
    if len(old) > INLINE_LIMIT or len(new) > INLINE_LIMIT:
        return ((0, len(old)),) if old else (), ((0, len(new)),) if new else ()
    left: list[tuple[int, int]] = []
    right: list[tuple[int, int]] = []
    matcher = SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if i2 > i1:
            left.append((i1, i2))
        if j2 > j1:
            right.append((j1, j2))
    return tuple(left), tuple(right)


def build_rows(old: str, new: str) -> SideBySide:
    """Align ``old`` (left) and ``new`` (right) line by line."""
    a = split_lines(old)
    b = split_lines(new)
    rows: list[DiffRow] = []
    changes: list[int] = []
    previous_equal = True
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, a, b).get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                i, j = i1 + offset, j1 + offset
                rows.append(DiffRow(RowKind.EQUAL, i + 1, a[i], j + 1, b[j]))
            previous_equal = True
            continue
        if previous_equal:
            changes.append(len(rows))
        previous_equal = False
        paired = min(i2 - i1, j2 - j1) if tag == "replace" else 0
        for offset in range(paired):
            i, j = i1 + offset, j1 + offset
            left_spans, right_spans = inline_spans(a[i], b[j])
            rows.append(
                DiffRow(RowKind.MODIFIED, i + 1, a[i], j + 1, b[j], left_spans, right_spans)
            )
        for i in range(i1 + paired, i2):
            rows.append(DiffRow(RowKind.DELETED, i + 1, a[i], None, None))
        for j in range(j1 + paired, j2):
            rows.append(DiffRow(RowKind.INSERTED, None, None, j + 1, b[j]))
    return SideBySide(tuple(rows), tuple(changes))
