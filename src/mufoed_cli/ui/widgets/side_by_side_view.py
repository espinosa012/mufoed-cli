"""Two aligned columns of a diff in one scrolling widget (Textual's Line API)."""

from __future__ import annotations

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual.binding import Binding
from textual.geometry import Size
from textual.message import Message
from textual.scroll_view import ScrollView
from textual.strip import Strip

from mufoed_cli.editing.side_by_side import DiffRow, RowKind, SideBySide, Spans
from mufoed_cli.theme.builder import DiffStyles, load_diff_styles

TAB = "    "
CONTEXT_ROWS = 3
"""Rows kept above a change when jumping to it."""


def _display(text: str) -> str:
    """Tabs as spaces and control characters as ``·`` (one cell each)."""
    text = text.replace("\t", TAB)
    return "".join("·" if ord(char) < 32 or ord(char) == 127 else char for char in text)


def _display_spans(text: str, spans: Spans) -> Spans:
    """``spans`` moved to where they are once tabs are expanded."""
    if "\t" not in text:
        return spans
    shift = [0]
    for char in text:
        shift.append(shift[-1] + (len(TAB) - 1 if char == "\t" else 0))
    return tuple((start + shift[start], end + shift[end]) for start, end in spans)


class SideBySideView(ScrollView, can_focus=True):
    """The old text on the left and the new one on the right, scrolled together."""

    DEFAULT_CSS = """
    SideBySideView {
        height: 1fr;
        scrollbar-gutter: stable;
    }
    """

    BINDINGS = [
        Binding("n,f7", "next_change", "Next change"),
        Binding("p,shift+f7", "previous_change", "Previous change"),
    ]

    class ChangeChanged(Message):
        """The change shown is now ``index`` (0-based) of ``total``."""

        def __init__(self, index: int, total: int) -> None:
            super().__init__()
            self.index = index
            self.total = total

    def __init__(
        self,
        model: SideBySide,
        *,
        styles: DiffStyles | None = None,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name=name, id=id, classes=classes)
        self.model = model
        self.diff_styles = styles or load_diff_styles()
        self.current_change = -1
        numbers = [row.left_number or 0 for row in model.rows]
        numbers += [row.right_number or 0 for row in model.rows]
        self._number_width = len(str(max(numbers, default=0))) if numbers else 1
        self._longest = max(
            (
                len(_display(text))
                for row in model.rows
                for text in (row.left, row.right)
                if text is not None
            ),
            default=0,
        )

    # ---------- layout ----------

    def _halves(self) -> tuple[int, int]:
        """Widths of the left and right columns (the separator takes one cell)."""
        width = max(self.scrollable_content_region.width, 3)
        left = (width - 1) // 2
        return left, width - 1 - left

    def _text_width(self, half: int) -> int:
        return max(half - self._number_width - 2, 1)

    def _update_virtual_size(self) -> None:
        left, _right = self._halves()
        overflow = max(self._longest - self._text_width(left), 0)
        width = self.scrollable_content_region.width + overflow
        self.virtual_size = Size(width, len(self.model.rows))

    def on_mount(self) -> None:
        self._update_virtual_size()
        if self.model.changes:
            self.call_after_refresh(self.go_to_change, 0)
        else:
            self.post_message(self.ChangeChanged(-1, 0))

    def on_resize(self) -> None:
        self._update_virtual_size()

    # ---------- painting ----------

    def _row_styles(self, kind: RowKind, left: bool) -> tuple[Style, Style]:
        styles = self.diff_styles
        if kind is RowKind.MODIFIED:
            return styles.modified, styles.modified_span
        if kind is RowKind.DELETED and left:
            return styles.deleted, styles.deleted_span
        if kind is RowKind.INSERTED and not left:
            return styles.inserted, styles.inserted_span
        return styles.text, styles.text

    def _half(self, row: DiffRow, left: bool, width: int, offset: int) -> Strip:
        number = row.left_number if left else row.right_number
        text = row.left if left else row.right
        if text is None or number is None:
            return Strip([Segment(" " * width, self.diff_styles.gap)], width)
        line_style, span_style = self._row_styles(row.kind, left)
        spans = row.left_spans if left else row.right_spans
        shown = Text(_display(text), style=line_style, no_wrap=True, end="")
        for start, end in _display_spans(text, spans):
            shown.stylize(span_style, start, end)
        text_width = self._text_width(width)
        visible = shown[offset : offset + text_width]
        gutter = Style(color=self.diff_styles.line_number.color, bgcolor=line_style.bgcolor)
        segments = [Segment(f"{number:>{self._number_width}} ", gutter), Segment(" ", line_style)]
        # Slicing drops the base style: put the line's style back under the spans.
        segments += list(Segment.apply_style(visible.render(self.app.console), line_style))
        return Strip(segments).crop_extend(0, width, line_style)

    def render_line(self, y: int) -> Strip:
        scroll_x, scroll_y = self.scroll_offset
        index = scroll_y + y
        width = self.scrollable_content_region.width
        if index >= len(self.model.rows):
            return Strip.blank(width, self.diff_styles.text)
        row = self.model.rows[index]
        left_width, right_width = self._halves()
        separator = Strip([Segment("│", self.diff_styles.separator)], 1)
        return Strip.join(
            [
                self._half(row, True, left_width, scroll_x),
                separator,
                self._half(row, False, right_width, scroll_x),
            ]
        )

    def rendered_lines(self) -> list[str]:
        """The visible rows as plain text (for tests)."""
        return [self.render_line(y).text for y in range(self.scrollable_content_region.height)]

    # ---------- changes ----------

    def go_to_change(self, index: int) -> None:
        changes = self.model.changes
        if not changes:
            return
        index = max(0, min(index, len(changes) - 1))
        self.current_change = index
        self.scroll_to(y=max(changes[index] - CONTEXT_ROWS, 0), animate=False, immediate=True)
        self.post_message(self.ChangeChanged(index, len(changes)))

    def action_next_change(self) -> None:
        if self.model.changes:
            self.go_to_change(min(self.current_change + 1, len(self.model.changes) - 1))

    def action_previous_change(self) -> None:
        if self.model.changes:
            self.go_to_change(max(self.current_change - 1, 0))
