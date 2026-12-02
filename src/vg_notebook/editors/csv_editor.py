"""CSV Editor component with tabular and raw text views.

Both views are projections of a single :class:`CsvDocument`, whose text is what
gets saved (see openspec change ``csv-data-integrity``).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Literal, NamedTuple

import pyperclip
from pyperclip import PyperclipException
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.coordinate import Coordinate
from textual.message import Message
from textual.widgets import DataTable, TextArea

from vg_notebook.documents import ColumnWidthsChanged, DocumentStateChanged
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.text_keys import KeyboardTextArea
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.theme import load_csv_theme

CARET = "▏"
"""Shown after the text of the cell (or header) being edited."""
EDITING_STYLE = "underline bold"
HEADER_SELECTED_STYLE = "reverse bold"


class UndoEntry(NamedTuple):
    """One undoable grid edit.

    ``row`` uses grid coordinates: ``-1`` is the header, ``0`` the first data row.
    For ``insert_row`` entries, ``row`` is the grid index of the inserted row.
    """

    kind: Literal["cell", "insert_row"]
    row: int
    col: int
    value: str


class CsvGrid(DataTable):
    """Tabular CSV view with editable cells."""

    DEFAULT_COLUMN_WIDTH = 16

    BINDINGS = [
        Binding(KeyEnum.ENTER, "commit_and_move_down", show=False),
        Binding(KeyEnum.F2, "start_edit", show=False),
        Binding(KeyEnum.TAB, "commit_and_move_right", show=False),
        Binding(KeyEnum.SHIFT_TAB, "commit_and_move_left", show=False),
        Binding(KeyEnum.RIGHT, "cursor_right", show=False),
        Binding(KeyEnum.LEFT, "cursor_left", show=False),
        Binding(KeyEnum.DOWN, "cursor_down", show=False),
        Binding(KeyEnum.UP, "cursor_up", show=False),
        Binding(KeyEnum.CTRL_Z, "undo", "Undo", show=False),
        Binding(KeyEnum.CTRL_Y, "redo", "Redo", show=False),
        Binding(KeyEnum.CTRL_C, "copy", "Copy", show=False),
        Binding(KeyEnum.CTRL_X, "cut", "Cut", show=False),
        Binding(KeyEnum.CTRL_V, "paste", "Paste", show=False),
        Binding(KeyEnum.HOME, "move_to_header", "Header", show=False),
        Binding(KeyEnum.CTRL_UP, "move_to_header", show=False),
        Binding(KeyEnum.ALT_ENTER, "insert_row_below", "Insert Row", show=False),
        Binding(KeyEnum.CTRL_SHIFT_LEFT, "narrow_column", "Narrow Col", show=False),
        Binding(KeyEnum.CTRL_SHIFT_RIGHT, "widen_column", "Widen Col", show=False),
    ]

    def __init__(
        self,
        document: CsvDocument,
        *,
        column_colors: list[str] | None = None,
        column_widths: list[int] | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ) -> None:
        self._data_change_callback: Callable[[], None] | None = None
        self._save_widths: Callable[[], None] | None = None
        super().__init__(show_header=True, show_row_labels=True, id=_id, classes=classes)
        self._column_colors = column_colors or []
        self._editing_cell: Coordinate | None = None
        self._edit_buffer = ""
        self._edit_original = ""
        self._undo_stack: list[UndoEntry] = []
        self._redo_stack: list[UndoEntry] = []
        self.cursor_type = "cell"
        self._document = document
        self._column_widths: list[int] = list(column_widths) if column_widths else []
        self._resizing_col: int | None = None
        self._resize_start_x: int = 0
        self._resize_start_width: int = 0
        self._header_column: int | None = None
        self._load_data()

    @property
    def document(self) -> CsvDocument:
        """The document this grid displays and edits."""
        return self._document

    @property
    def data(self) -> list[list[str]]:
        """Data rows (excluding header), as stored in the document."""
        return self._document.data_rows

    @property
    def header(self) -> list[str]:
        """Header row, as stored in the document."""
        return self._document.header

    # ------------------------------------------------------------ document io
    # Grid rows map to document rows shifted by one: the header (-1) is row 0.

    def _cell_plain(self, row: int, col: int) -> str:
        """Value of a cell in grid coordinates (``row == -1`` is the header)."""
        return self._document.get_cell(row + 1, col)

    def _set_cell_value(self, row: int, col: int, value: str) -> None:
        """Set a cell in grid coordinates (``row == -1`` is the header)."""
        self._document.set_cell(row + 1, col, value)

    def _load_data(self) -> None:
        """(Re)build the table from the document (only needed when rows are inserted)."""
        self.clear(columns=True)
        width = self._document.width
        if width == 0:
            return

        if len(self._column_widths) < width:
            self._column_widths.extend(
                [self.DEFAULT_COLUMN_WIDTH] * (width - len(self._column_widths))
            )
        for col_idx in range(width):
            self.add_column(self._label_text(col_idx), width=self._column_widths[col_idx])

        for row_idx, row in enumerate(self._document.data_rows, start=1):
            padded = row + [""] * (width - len(row))
            styled_row = [self._styled_cell(val, col_idx) for col_idx, val in enumerate(padded)]
            self.add_row(*styled_row, label=str(row_idx))

        if self.row_count > 0:
            self.cursor_coordinate = Coordinate(0, 0)

    # --------------------------------------------------------------- painting

    def _styled_cell(self, value: str, column_index: int, *, editing: bool = False) -> Text:
        """Style a cell with its column colour; a cell being edited shows a caret."""
        color = ""
        if self._column_colors:
            color = self._column_colors[column_index % len(self._column_colors)]
        if editing:
            return Text(value + CARET, style=f"{color} {EDITING_STYLE}".strip())
        return Text(str(value), style=color or "")

    def _label_text(self, col: int) -> Text:
        """Header label of a column: plain, selected or being edited."""
        value = self._cell_plain(-1, col)
        if self._editing_cell == Coordinate(-1, col):
            return Text(value + CARET, style=EDITING_STYLE)
        if self._header_column == col:
            return Text(value, style=HEADER_SELECTED_STYLE)
        return Text(value)

    def _render_column_label(self, col: int) -> None:
        """Repaint one header label without rebuilding the table."""
        if not 0 <= col < len(self.ordered_columns):
            return
        self.ordered_columns[col].label = self._label_text(col)
        self._reflow()

    def _reflow(self) -> None:
        """Make the table re-measure its columns and repaint the header.

        Mutating ``Column.width`` / ``label`` is not enough on its own: updating one
        cell (with its own value and ``update_width``) clears the render caches and
        recomputes the virtual size on the next idle.
        """
        if self.row_count and self.ordered_columns:
            origin = Coordinate(0, 0)
            key = self.coordinate_to_cell_key(origin)
            super().update_cell(
                key.row_key, key.column_key, self.get_cell_at(origin), update_width=True
            )
        else:
            self.refresh(layout=True)

    def _refresh_cell_display(self, row: int, col: int) -> None:
        """Reflect a document value in the table (``row == -1`` is the header)."""
        if row == -1:
            self._render_column_label(col)
            return
        row_key = self._row_locations.get_key(row)
        if row_key is None or col >= len(self.ordered_columns):
            return
        col_key = self.ordered_columns[col].key
        editing = self._editing_cell == Coordinate(row, col)
        styled = self._styled_cell(self._cell_plain(row, col), col, editing=editing)
        self.update_cell(row_key, col_key, styled)

    def _show_value(self, row: int, col: int) -> None:
        """Repaint a cell after its value or edit state changed."""
        self._refresh_cell_display(row, col)
        if row == -1:
            # Header labels are repainted without update_cell: notify by hand.
            self._notify_data_changed()

    def _row_values_at(self, row_index: int) -> list[str]:
        """Get the document values of a row."""
        if row_index < 0 or row_index >= len(self.rows):
            return []
        return [self._cell_plain(row_index, col) for col in range(len(self.ordered_columns))]

    def get_row_values(self, row_index: int) -> list[str]:
        """Get values of a specific row."""
        return self._row_values_at(row_index)

    def update_cell(self, row_key, column_key, value, *, update_width=False):
        """Override to track data changes when cells are updated."""
        super().update_cell(row_key, column_key, value, update_width=update_width)
        self._notify_data_changed()

    def _notify_data_changed(self) -> None:
        """Notify parent that data changed."""
        if self._data_change_callback is not None:
            self._data_change_callback()

    # ----------------------------------------------------------------- header

    class HeaderHighlighted(Message):
        """The selected header cell changed (``column`` is None when leaving the header)."""

        def __init__(self, grid: CsvGrid, column: int | None) -> None:
            super().__init__()
            self.grid = grid
            self.column = column

        @property
        def control(self) -> CsvGrid:
            return self.grid

    @property
    def header_column(self) -> int | None:
        """Column whose header cell is selected, or None while in the data rows."""
        return self._header_column

    def _set_header_column(self, col: int | None) -> None:
        """Select a header cell (or leave the header with None)."""
        if col == self._header_column:
            return
        previous = self._header_column
        self._header_column = col
        self.show_cursor = col is None
        for changed in (previous, col):
            if changed is not None:
                self._render_column_label(changed)
        self.post_message(self.HeaderHighlighted(self, col))

    def _leave_header(self) -> None:
        """Go back to the first data row, in the same column."""
        col = self._header_column
        if col is None:
            return
        self._set_header_column(None)
        if self.rows:
            self.cursor_coordinate = Coordinate(0, col)

    def _move_header(self, delta: int) -> None:
        """Select the header cell ``delta`` columns away (within bounds)."""
        if self._header_column is None:
            return
        last = len(self.ordered_columns) - 1
        self._set_header_column(max(0, min(last, self._header_column + delta)))

    def _target(self) -> tuple[int, int]:
        """The cell keys act on: the selected header cell, or the cursor."""
        if self._header_column is not None:
            return -1, self._header_column
        row, col = self.cursor_coordinate
        return row, col

    # ---------------------------------------------------------------- actions

    def action_start_edit(self) -> None:
        """Start editing current cell."""
        self._start_edit()

    def action_commit_and_move_down(self) -> None:
        """Commit current edit and move to cell below."""
        self._commit_and_move(KeyEnum.ENTER)

    def action_commit_and_move_right(self) -> None:
        """Commit current edit and move to cell on the right."""
        self._commit_and_move(KeyEnum.TAB)

    def action_commit_and_move_left(self) -> None:
        """Commit current edit and move to cell on the left."""
        self._commit_and_move(KeyEnum.SHIFT_TAB)

    def action_move_to_header(self) -> None:
        """Select the header cell of the current column (Home / Ctrl+Up)."""
        if self._editing_cell is not None:
            self._commit_edit()
        if self._header_column is not None or not self.ordered_columns:
            return
        self._set_header_column(self.cursor_column if self.rows else 0)

    def action_insert_row_below(self) -> None:
        """Insert a new empty row below the cursor (or the first row if there is none)."""
        if self._editing_cell is not None:
            self._commit_edit()
        self._leave_header()
        if self._document.width == 0:
            return
        if self.rows:
            cursor_row, cursor_col = self.cursor_coordinate
            insert_at = cursor_row + 1
        else:
            insert_at, cursor_col = 0, 0
        self._document.insert_row(insert_at + 1)
        self._undo_stack.append(UndoEntry("insert_row", insert_at, 0, ""))
        self._redo_stack.clear()
        self._load_data()
        self.cursor_coordinate = Coordinate(insert_at, cursor_col)
        self._notify_data_changed()

    def _current_column(self) -> int:
        return self._header_column if self._header_column is not None else self.cursor_column

    def action_widen_column(self) -> None:
        """Widen the current column by 2 characters."""
        col = self._current_column()
        if 0 <= col < len(self._column_widths):
            self._set_column_width(col, min(self._column_widths[col] + 2, 80))
            self._save_widths_callback()

    def action_narrow_column(self) -> None:
        """Narrow the current column by 2 characters."""
        col = self._current_column()
        if 0 <= col < len(self._column_widths):
            self._set_column_width(col, max(self._column_widths[col] - 2, 3))
            self._save_widths_callback()

    # ---------------------------------------------------------------- editing

    def _commit_and_move(self, direction: str) -> None:
        """Commit edit and move to next cell based on direction."""
        if self._editing_cell is not None:
            self._commit_edit()
        if direction == KeyEnum.ENTER:
            self.action_cursor_down()
        elif direction == KeyEnum.SHIFT_TAB:
            self.action_cursor_left()
        else:
            self.action_cursor_right()
        self._start_edit()

    def _start_edit(self, initial: str | None = None) -> None:
        """Begin editing the target cell (header cell or cursor cell)."""
        row, col = self._target()
        if row != -1 and not 0 <= row < len(self.rows):
            return
        original = self._cell_plain(row, col)
        self._editing_cell = Coordinate(row, col)
        self._edit_original = original
        if initial is None:
            self._edit_buffer = original
            self._refresh_cell_display(row, col)
        else:
            self._edit_buffer = initial
            self._apply_edit_buffer()

    def _apply_edit_buffer(self) -> None:
        """Apply current buffer to cell."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        self._set_cell_value(row, col, self._edit_buffer)
        self._show_value(row, col)

    def _commit_edit(self) -> None:
        """Commit current edit."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        previous = self._edit_original
        self._editing_cell = None
        self._set_cell_value(row, col, self._edit_buffer)
        self._show_value(row, col)
        self._push_undo(row, col, previous)

    def _cancel_edit(self) -> None:
        """Cancel current edit."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        self._editing_cell = None
        self._set_cell_value(row, col, self._edit_original)
        self._show_value(row, col)

    def _clear_target(self) -> None:
        """Empty the target cell, undoably (Backspace / Delete outside an edit)."""
        row, col = self._target()
        previous = self._cell_plain(row, col)
        self._set_cell_value(row, col, "")
        self._show_value(row, col)
        self._push_undo(row, col, previous)

    def _push_undo(self, row: int, col: int, previous: str) -> None:
        """Push undo entry if the value actually changed."""
        if self._cell_plain(row, col) != previous:
            self._undo_stack.append(UndoEntry("cell", row, col, previous))
            self._redo_stack.clear()

    def _swap_cell_value(
        self, row: int, col: int, new_value: str, target_stack: list[UndoEntry]
    ) -> None:
        """Swap cell value, pushing old value to target stack."""
        old = self._cell_plain(row, col)
        self._set_cell_value(row, col, new_value)
        self._show_value(row, col)
        target_stack.append(UndoEntry("cell", row, col, old))

    def action_undo(self) -> None:
        """Undo last edit."""
        if self._editing_cell is not None:
            self._cancel_edit()
            return
        if not self._undo_stack:
            return
        entry = self._undo_stack.pop()
        if entry.kind == "insert_row":
            self._document.delete_row(entry.row + 1)
            self._redo_stack.append(entry)
            self._load_data()
            self._notify_data_changed()
            return
        self._swap_cell_value(entry.row, entry.col, entry.value, self._redo_stack)
        self._notify_data_changed()

    def action_redo(self) -> None:
        """Redo last undone edit."""
        if not self._redo_stack:
            return
        entry = self._redo_stack.pop()
        if entry.kind == "insert_row":
            self._document.insert_row(entry.row + 1)
            self._undo_stack.append(entry)
            self._load_data()
            self._notify_data_changed()
            return
        self._swap_cell_value(entry.row, entry.col, entry.value, self._undo_stack)
        self._notify_data_changed()

    def action_copy(self) -> None:
        """Copy the target cell value to the clipboard."""
        row, col = self._target()
        try:
            pyperclip.copy(self._cell_plain(row, col))
        except PyperclipException:
            pass

    def action_cut(self) -> None:
        """Copy the target cell value to the clipboard and empty the cell (undoable)."""
        if self._editing_cell is not None:
            self._commit_edit()
        self.action_copy()
        self._clear_target()

    def action_paste(self) -> None:
        """Replace the target cell value with the clipboard (undoable)."""
        try:
            text = pyperclip.paste()
        except PyperclipException:
            return
        if self._editing_cell is not None:
            self._commit_edit()
        row, col = self._target()
        if row != -1 and not 0 <= row < len(self.rows):
            return
        previous = self._cell_plain(row, col)
        self._set_cell_value(row, col, text)
        self._show_value(row, col)
        self._push_undo(row, col, previous)

    # ------------------------------------------------------------------- keys

    @staticmethod
    def _consume(event: events.Key) -> None:
        event.stop()
        event.prevent_default()

    def _on_header_key(self, event: events.Key) -> None:
        """Keys while a header cell is selected (see design D1)."""
        key = event.key
        editing = self._editing_cell is not None
        if key == KeyEnum.ESCAPE:
            self._consume(event)
            if editing:
                self._cancel_edit()
            else:
                self._leave_header()
        elif key in (KeyEnum.ENTER, KeyEnum.DOWN):
            self._consume(event)
            self._commit_edit()
            self._leave_header()
        elif key in (KeyEnum.TAB, KeyEnum.SHIFT_TAB):
            self._consume(event)
            self._commit_edit()
            self._move_header(-1 if key == KeyEnum.SHIFT_TAB else 1)
            self._start_edit()
        elif key in (KeyEnum.LEFT, KeyEnum.RIGHT):
            self._consume(event)
            self._commit_edit()
            self._move_header(-1 if key == KeyEnum.LEFT else 1)
        elif key in (KeyEnum.UP, KeyEnum.HOME, KeyEnum.CTRL_UP):
            self._consume(event)
        elif key == KeyEnum.F2:
            self._consume(event)
            if not editing:
                self._start_edit()
        elif key in (KeyEnum.BACKSPACE, KeyEnum.DELETE):
            self._consume(event)
            self._edit_key(key) if editing else self._clear_target()
        elif event.character is not None and len(event.character) == 1 and event.is_printable:
            self._consume(event)
            self._type_character(event.character)

    def _edit_key(self, key: str) -> None:
        """Backspace / Delete inside an edit."""
        self._edit_buffer = self._edit_buffer[:-1] if key == KeyEnum.BACKSPACE else ""
        self._apply_edit_buffer()

    def _type_character(self, character: str) -> None:
        """A printable key: append while editing the target, otherwise start a new edit."""
        target = Coordinate(*self._target())
        if self._editing_cell is not None and self._editing_cell == target:
            self._edit_buffer += character
            self._apply_edit_buffer()
            return
        self._commit_edit()
        self._start_edit(initial=character)

    def on_key(self, event: events.Key) -> None:
        """Handle key events for cell and header editing."""
        if self._header_column is not None:
            self._on_header_key(event)
            return
        if not self.rows:
            return

        key = event.key
        editing = self._editing_cell is not None
        if editing and key == KeyEnum.ESCAPE:
            self._consume(event)
            self._cancel_edit()
        elif key in (KeyEnum.ENTER, KeyEnum.TAB, KeyEnum.SHIFT_TAB):
            self._consume(event)
            self._commit_and_move(key)
        elif key in (KeyEnum.BACKSPACE, KeyEnum.DELETE):
            self._consume(event)
            self._edit_key(key) if editing else self._clear_target()
        elif key == KeyEnum.ALT_ENTER:
            self._consume(event)
            self.action_insert_row_below()
        elif event.character is not None and len(event.character) == 1 and event.is_printable:
            self._consume(event)
            self._type_character(event.character)

    # ---------------------------------------------------------- column widths

    @property
    def column_widths(self) -> list[int]:
        return list(self._column_widths)

    @column_widths.setter
    def column_widths(self, widths: list[int]) -> None:
        self._column_widths = list(widths)
        missing = len(self.ordered_columns) - len(self._column_widths)
        if missing > 0:
            self._column_widths.extend([self.DEFAULT_COLUMN_WIDTH] * missing)
        for col, column in enumerate(self.ordered_columns):
            column.width = self._column_widths[col]
        self._reflow()

    def _set_column_width(self, col: int, width: int) -> None:
        """Change one column's width in place (keeps the cursor and the scroll)."""
        self._column_widths[col] = width
        if col < len(self.ordered_columns):
            self.ordered_columns[col].width = width
            self._reflow()

    def _column_boundaries(self) -> list[tuple[int, int, int]]:
        """Return [(left, right, col_index), ...] for each column."""
        row_label_width = len(str(max(self.row_count, 1))) + 2
        boundaries = []
        x_left = row_label_width + 1
        for col_idx, width in enumerate(self._column_widths):
            x_right = x_left + width
            boundaries.append((x_left, x_right, col_idx))
            x_left = x_right + 1
        return boundaries

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if self._resizing_col is not None:
            return
        boundaries = self._column_boundaries()
        for _left, right, col_idx in boundaries:
            if right - 2 <= event.x <= right + 1:
                self._resizing_col = col_idx
                self._resize_start_x = event.x
                self._resize_start_width = self._column_widths[col_idx]
                self.capture_mouse()
                event.stop()
                return

    def on_mouse_up(self, event: events.MouseUp) -> None:
        if self._resizing_col is not None:
            self.release_mouse()
            self._resizing_col = None
            self._save_widths_callback()
            event.stop()

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if self._resizing_col is None:
            return
        dx = event.x - self._resize_start_x
        new_width = max(3, self._resize_start_width + dx)
        if new_width != self._column_widths[self._resizing_col]:
            self._set_column_width(self._resizing_col, new_width)

    def _save_widths_callback(self) -> None:
        if self._save_widths is not None:
            self._save_widths()


class CsvRawEditor(KeyboardTextArea):
    """Raw CSV text view: the text editor's keyboard, without assistants or auto-pairs.

    ``Tab`` inserts a real tab character (useful for TSV) and never moves the focus.
    """

    BINDINGS = [
        *KeyboardTextArea.BINDINGS,
        Binding(KeyEnum.SUPER_W, "request_close_tab", show=False, priority=True),
    ]

    def __init__(
        self,
        text: str,
        *,
        delimiter: str = ",",
        column_colors: list[str] | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ) -> None:
        self._data_change_callback: Callable[[], None] | None = None
        super().__init__(
            text,
            id=_id,
            classes=classes,
            show_line_numbers=True,
        )
        self._delimiter = delimiter
        self._column_colors = column_colors or []
        self.cursor_blink = False
        self.soft_wrap = False
        self.tab_behavior = "indent"
        self.indent_type = "tabs"

    @property
    def delimiter(self) -> str:
        """Get delimiter."""
        return self._delimiter

    def _notify_data_changed(self) -> None:
        """Notify parent that data changed."""
        if self._data_change_callback is not None:
            self._data_change_callback()

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle text changes."""
        self._notify_data_changed()


class CsvEditor(Container):
    """CSV editor with toggle between grid and raw text views.

    Features:
    - Ctrl+, / Ctrl+T toggle between tabular (grid) and raw text views
    - Both views edit the same :class:`CsvDocument`
    - The raw view keeps the typed text verbatim until the grid edits it
    - Column colors from theme
    """

    BINDINGS = [
        Binding(
            f"{KeyEnum.CTRL_COMMA},{KeyEnum.CTRL_T}",
            "toggle_view",
            "Toggle CSV View",
            show=True,
            key_display="Ctrl+T",
        ),
    ]

    def __init__(
        self,
        initial_data: list[list[str]] | None = None,
        *,
        document: CsvDocument | None = None,
        file_path: Path | None = None,
        delimiter: str = ",",
        column_widths: list[int] | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(id=_id, classes=classes)
        self.file_path = file_path
        if document is None:
            document = CsvDocument.from_rows(initial_data or [], delimiter=delimiter)
        self._document = document
        self._column_widths: list[int] | None = list(column_widths) if column_widths else None
        self._current_view: Literal["grid", "raw"] = "grid"
        # Set by the discard flow (dirty = False) until the next edit.
        self._discarded = False
        self._last_dirty = document.is_dirty
        # Raw view text exactly as the TextArea loaded it (it normalizes newlines).
        self._raw_loaded_text: str | None = None
        # Document text when the raw view was created (restored if it is left untouched).
        self._raw_text_at_load = document.text
        self._last_text = document.text

        csv_theme = load_csv_theme()
        column_colors = csv_theme.get("column_colors", [])
        self._column_colors: list[str] = column_colors if isinstance(column_colors, list) else []

        self._grid: CsvGrid | None = None
        self._raw_editor: CsvRawEditor | None = None
        self._undo_stack: list[UndoEntry] = []
        self._redo_stack: list[UndoEntry] = []

    def compose(self) -> ComposeResult:
        """Compose the editor with current view."""
        if self._current_view == "grid":
            yield self._get_grid()
        else:
            yield self._get_raw_editor()

    def on_mount(self) -> None:
        """Focus the grid when mounted."""
        self.focus_current_view()

    def focus(self, scroll_top: bool = True) -> None:
        """Focus the appropriate child view."""
        self.focus_current_view()

    def focus_current_view(self) -> None:
        """Focus the current view (grid or raw)."""
        if self._current_view == "grid" and self._grid:
            self._grid.focus()
        elif self._current_view == "raw" and self._raw_editor:
            self._raw_editor.focus()

    @property
    def editor(self) -> CsvGrid | CsvRawEditor | None:
        """Return the current editor view."""
        if self._current_view == "grid":
            return self._grid
        return self._raw_editor

    @property
    def document(self) -> CsvDocument:
        """The document both views edit."""
        return self._document

    @property
    def current_view(self) -> Literal["grid", "raw"]:
        """Which view is shown: the table (``grid``) or the text (``raw``)."""
        return self._current_view

    @property
    def grid(self) -> CsvGrid | None:
        """The table view, or None while the text view is shown."""
        return self._grid

    @property
    def raw_editor(self) -> CsvRawEditor | None:
        """The text view, or None while the table view is shown."""
        return self._raw_editor

    def _get_grid(self) -> CsvGrid:
        """Create the grid view."""
        self._grid = CsvGrid(
            self._document,
            column_colors=self._column_colors,
            column_widths=self._column_widths,
        )
        self._grid._data_change_callback = self._on_data_changed
        self._grid._undo_stack = self._undo_stack
        self._grid._redo_stack = self._redo_stack
        self._grid._save_widths = self._save_column_widths
        return self._grid

    def _save_column_widths(self) -> None:
        """Persist column widths to config."""
        if self._grid and self._grid.column_widths:
            self._column_widths = self._grid.column_widths
        if self._column_widths and self.file_path is not None:
            self.post_message(ColumnWidthsChanged(self.file_path.resolve(), self._column_widths))

    def _get_raw_editor(self) -> CsvRawEditor:
        """Create the raw editor view from the document text."""
        self._raw_editor = CsvRawEditor(
            self._document.text,
            delimiter=self._document.delimiter,
            column_colors=self._column_colors,
        )
        self._raw_loaded_text = self._raw_editor.text
        self._raw_text_at_load = self._document.text
        self._raw_editor._data_change_callback = self._on_data_changed
        return self._raw_editor

    # ------------------------------------------------------------------ state

    @property
    def dirty(self) -> bool:
        """Whether the content differs from the last saved state."""
        return False if self._discarded else self._document.is_dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        """``dirty = False`` marks the changes as discarded until the next edit."""
        self._discarded = not value

    @property
    def data(self) -> list[list[str]]:
        """Current data rows (excluding header)."""
        return self._document.data_rows

    @property
    def header(self) -> list[str]:
        """Current header row."""
        return self._document.header

    @property
    def delimiter(self) -> str:
        """Delimiter of this file (fixed while it is open)."""
        return self._document.delimiter

    def _on_data_changed(self) -> None:
        """Handle notifications from child views."""
        if self._current_view == "raw" and self._raw_editor is not None:
            raw_text = self._raw_editor.text
            if raw_text == self._raw_loaded_text:
                # Untouched (TextArea may have normalized newlines): keep the original.
                self._document.set_text(self._raw_text_at_load)
            else:
                self._document.set_text(raw_text)
                # Grid undo entries refer to positions the raw edit may have moved.
                self._undo_stack.clear()
                self._redo_stack.clear()
        self._update_dirty_state()

    def _update_dirty_state(self) -> None:
        """Refresh the tab label when the dirty state changes."""
        if self._document.text != self._last_text:
            # A real edit: a previous "discard" no longer applies.
            self._last_text = self._document.text
            self._discarded = False
        is_dirty = self._document.is_dirty
        if is_dirty != self._last_dirty:
            self._last_dirty = is_dirty
            self._notify_change()

    def _notify_change(self) -> None:
        """Tell the host that the dirty state or path changed."""
        self.post_message(DocumentStateChanged(self))

    def mark_saved(self) -> None:
        """Mark current state as saved."""
        self._document.mark_saved()
        if self._raw_editor is not None:
            self._raw_loaded_text = self._raw_editor.text
            self._raw_text_at_load = self._document.text
        self._discarded = False
        self._last_dirty = False
        self._last_text = self._document.text
        self._notify_change()

    def action_toggle_view(self) -> None:
        """Toggle between grid and raw views (Ctrl+, / Ctrl+T)."""
        self._current_view = "raw" if self._current_view == "grid" else "grid"
        self._grid = None
        self._raw_editor = None
        self.refresh(recompose=True)
        self.call_next(self._focus_current_view)

    def _focus_current_view(self) -> None:
        """Focus the current view after toggle."""
        if self._current_view == "grid" and self._grid:
            self._grid.focus()
        elif self._current_view == "raw" and self._raw_editor:
            self._raw_editor.focus()

    # ---------------------------------------------------------- EditableDocument

    @property
    def display_name(self) -> str:
        return self.file_path.name if self.file_path is not None else "untitled"

    @property
    def is_read_only(self) -> bool:
        return False

    @property
    def write_newline(self) -> str | None:
        # The document carries its own line endings: write them verbatim.
        return ""

    def text_to_save(self) -> str:
        return self._document.text

    def saved_as(self, path: Path) -> None:
        self.file_path = path
        self.mark_saved()

    def to_csv_text(self) -> str:
        """CSV content to save (the document text)."""
        return self._document.text
