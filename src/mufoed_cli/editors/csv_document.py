"""Pure-Python CSV document model shared by the table and raw views.

The document text is the source of truth (what gets saved). Rows are derived
from it with the standard ``csv`` module. Edits made through rows re-serialize
the text, except when the rows match the saved content again, in which case the
saved text is restored byte for byte.
"""

from __future__ import annotations

import csv
import io
import sys

DELIMITER_CANDIDATES: tuple[str, ...] = (",", ";", "\t", "|")
"""Delimiters considered by :func:`detect_delimiter`, in tie-break order."""

SNIFF_SAMPLE_SIZE = 64 * 1024

# Large cells (long notes, embedded JSON...) must not make parsing fail.
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

Rows = list[list[str]]


def parse(text: str, delimiter: str) -> Rows:
    """Parse CSV text into rows of strings.

    Quoted values may contain the delimiter, doubled quotes and line breaks.
    Blank lines become empty rows. Malformed input (for example an unclosed
    quote) is parsed leniently instead of raising.
    """
    if not text:
        return []
    reader = csv.reader(
        io.StringIO(text, newline=""),
        delimiter=delimiter,
        quotechar='"',
        doublequote=True,
        strict=False,
    )
    try:
        return [list(row) for row in reader]
    except csv.Error:
        # Last-resort fallback: never lose the text, even if it is not CSV.
        return [line.split(delimiter) for line in text.splitlines()]


def serialize(
    rows: Rows, delimiter: str, newline: str = "\n", trailing_newline: bool = True
) -> str:
    """Serialize rows as CSV text, quoting values only when needed.

    Each row keeps its own length. Values containing the delimiter, quotes or
    line breaks are quoted, so ``parse(serialize(rows)) == rows``. With
    ``trailing_newline=False`` the final line terminator is dropped; a trailing
    empty row cannot be represented in that case.
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(
        buffer,
        delimiter=delimiter,
        quotechar='"',
        doublequote=True,
        quoting=csv.QUOTE_MINIMAL,
        lineterminator=newline,
    )
    writer.writerows(rows)
    text = buffer.getvalue()
    if not trailing_newline and text.endswith(newline):
        text = text[: -len(newline)]
    return text


def _iter_outside_quotes(text: str):
    """Yield ``(index, char)`` for characters that are not inside quotes."""
    in_quotes = False
    for index, char in enumerate(text):
        if char == '"':
            in_quotes = not in_quotes
            continue
        if not in_quotes:
            yield index, char


def detect_newline(text: str) -> str:
    """Return the most frequent line terminator outside quoted values.

    Ties, and text without line breaks, default to ``"\\n"``.
    """
    counts = {"\r\n": 0, "\r": 0, "\n": 0}
    previous_cr = -2
    for index, char in _iter_outside_quotes(text):
        if char == "\r":
            counts["\r"] += 1
            previous_cr = index
        elif char == "\n":
            if previous_cr == index - 1:
                counts["\r"] -= 1
                counts["\r\n"] += 1
            else:
                counts["\n"] += 1
    best = max(counts.values())
    if best == 0:
        return "\n"
    winners = [newline for newline, count in counts.items() if count == best]
    return winners[0] if len(winners) == 1 else "\n"


def has_trailing_newline(text: str) -> bool:
    """Whether the text ends with a line break (empty text counts as yes)."""
    return not text or text.endswith(("\n", "\r"))


def _first_record(text: str) -> str:
    """Return the first CSV record (up to the first line break outside quotes)."""
    for index, char in _iter_outside_quotes(text):
        if char in "\r\n":
            return text[:index]
    return text


def _count_outside_quotes(text: str, needle: str) -> int:
    return sum(1 for _, char in _iter_outside_quotes(text) if char == needle)


def detect_delimiter(text: str, default: str, *, suffix: str = "") -> str:
    """Detect the delimiter of CSV text.

    1. ``.tsv`` files always use a tab.
    2. :class:`csv.Sniffer` restricted to :data:`DELIMITER_CANDIDATES`, accepted
       only if the delimiter appears in the first record.
    3. Otherwise, the candidate that appears most often in the first record.
       Ties prefer ``default`` when it is tied, else the candidate order.
    4. If no candidate appears (empty file, single column), ``default``.
    """
    if suffix.lower() == ".tsv":
        return "\t"
    sample = text[:SNIFF_SAMPLE_SIZE]
    first = _first_record(sample)
    try:
        sniffed = csv.Sniffer().sniff(sample, delimiters="".join(DELIMITER_CANDIDATES)).delimiter
    except csv.Error:
        sniffed = None
    if sniffed in DELIMITER_CANDIDATES and _count_outside_quotes(first, sniffed) > 0:
        return sniffed
    counts = {
        candidate: _count_outside_quotes(first, candidate) for candidate in DELIMITER_CANDIDATES
    }
    best = max(counts.values())
    if best == 0:
        return default
    tied = [candidate for candidate in DELIMITER_CANDIDATES if counts[candidate] == best]
    if len(tied) == 1:
        return tied[0]
    return default if default in tied else tied[0]


class CsvDocument:
    """CSV content plus the format details needed to save it faithfully."""

    def __init__(
        self,
        text: str = "",
        *,
        delimiter: str = ",",
        newline: str | None = None,
        trailing_newline: bool | None = None,
    ) -> None:
        self.delimiter = delimiter
        self.newline = newline if newline is not None else detect_newline(text)
        self.trailing_newline = (
            trailing_newline if trailing_newline is not None else has_trailing_newline(text)
        )
        self._text = text
        self._saved_text = text
        self._rows: Rows | None = None
        self._saved_rows: Rows | None = None

    # ------------------------------------------------------------ constructors

    @classmethod
    def from_text(cls, text: str, *, default_delimiter: str, suffix: str = "") -> CsvDocument:
        """Build a document from file content, detecting delimiter and newline."""
        delimiter = detect_delimiter(text, default_delimiter, suffix=suffix)
        return cls(text, delimiter=delimiter)

    @classmethod
    def from_rows(cls, rows: Rows, *, delimiter: str = ",") -> CsvDocument:
        """Build a document (already considered saved) from rows."""
        text = serialize([list(row) for row in rows], delimiter)
        return cls(text, delimiter=delimiter, newline="\n", trailing_newline=True)

    # ------------------------------------------------------------------ state

    @property
    def text(self) -> str:
        """Current content; this is exactly what gets saved."""
        return self._text

    @property
    def saved_text(self) -> str:
        """Content as last opened or saved."""
        return self._saved_text

    @property
    def is_dirty(self) -> bool:
        return self._text != self._saved_text

    def mark_saved(self) -> None:
        """Record the current text as the saved content."""
        self._saved_text = self._text
        self._saved_rows = None

    @property
    def rows(self) -> Rows:
        """A copy of the parsed rows (row 0 is the header)."""
        if self._rows is None:
            self._rows = parse(self._text, self.delimiter)
        return [list(row) for row in self._rows]

    @property
    def header(self) -> list[str]:
        rows = self.rows
        return rows[0] if rows else []

    @property
    def data_rows(self) -> Rows:
        return self.rows[1:]

    @property
    def width(self) -> int:
        """Number of cells in the longest row."""
        return max((len(row) for row in self.rows), default=0)

    def _saved_rows_parsed(self) -> Rows:
        if self._saved_rows is None:
            self._saved_rows = parse(self._saved_text, self.delimiter)
        return self._saved_rows

    # ---------------------------------------------------------------- editing

    def set_text(self, text: str) -> None:
        """Replace the content verbatim (raw view edits)."""
        if text == self._text:
            return
        self._text = text
        self._rows = None

    def set_rows(self, rows: Rows) -> None:
        """Replace the content from rows (table view edits)."""
        new_rows = [[str(value) for value in row] for row in rows]
        if new_rows == self._saved_rows_parsed():
            text = self._saved_text
        else:
            text = serialize(new_rows, self.delimiter, self.newline, self.trailing_newline)
        self._text = text
        self._rows = new_rows

    def get_cell(self, row: int, col: int) -> str:
        rows = self.rows
        if 0 <= row < len(rows) and 0 <= col < len(rows[row]):
            return rows[row][col]
        return ""

    def set_cell(self, row: int, col: int, value: str) -> None:
        """Set a cell, extending the row with empty cells when needed.

        Writing an empty value into a cell the row does not have is a no-op, so
        committing an untouched missing cell never changes the file.
        """
        if row < 0 or col < 0:
            return
        rows = self.rows
        if row >= len(rows) or col >= len(rows[row]):
            if value == "":
                return
            while len(rows) <= row:
                rows.append([])
            rows[row].extend([""] * (col + 1 - len(rows[row])))
        if rows[row][col] == value:
            return
        rows[row][col] = value
        self.set_rows(rows)

    def insert_row(self, index: int) -> None:
        """Insert an empty row (as wide as the document) at ``index``."""
        rows = self.rows
        index = max(0, min(index, len(rows)))
        rows.insert(index, [""] * max(self.width, 1))
        self.set_rows(rows)

    def delete_row(self, index: int) -> None:
        rows = self.rows
        if 0 <= index < len(rows):
            del rows[index]
            self.set_rows(rows)
