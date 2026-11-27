"""CSV Editor component with tabular and raw text views."""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import pyperclip
from pyperclip import PyperclipException
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.coordinate import Coordinate
from textual.widgets import DataTable, TextArea

from vg_notebook.editing.keys import KeyEnum
from vg_notebook.theme.theme_manager import load_csv_theme


class CsvDataFrame:
    """Wrapper around pandas DataFrame for CSV data management."""

    def __init__(self, data: list[list[str]] | None = None) -> None:
        if data:
            df = pd.DataFrame(data[1:], columns=data[0])
        else:
            df = pd.DataFrame()
        self._df = df

    @property
    def data(self) -> list[list[str]]:
        """Get data rows (excluding header) as list of lists."""
        if self._df.empty:
            return []
        return self._df.values.tolist()

    @property
    def header(self) -> list[str]:
        """Get header row."""
        if self._df.empty:
            return []
        return self._df.columns.tolist()

    @property
    def df(self) -> pd.DataFrame:
        """Get the underlying DataFrame."""
        return self._df

    def row_count(self) -> int:
        """Get number of data rows."""
        return len(self._df)

    def column_count(self) -> int:
        """Get number of columns."""
        return len(self._df.columns)

    def get_value(self, row_idx: int, col_idx: int) -> str:
        """Get cell value at row, col position."""
        if row_idx < 0 or row_idx >= self.row_count():
            return ""
        if col_idx < 0 or col_idx >= self.column_count():
            return ""
        return str(self._df.iloc[row_idx, col_idx])

    def set_value(self, row_idx: int, col_idx: int, value: str) -> None:
        """Set cell value at row, col position."""
        if row_idx < 0 or row_idx >= self.row_count():
            return
        if col_idx < 0 or col_idx >= self.column_count():
            return
        self._df.iloc[row_idx, col_idx] = value

    def get_header_value(self, col_idx: int) -> str:
        """Get header value at column index."""
        if col_idx < 0 or col_idx >= self.column_count():
            return ""
        return str(self._df.columns[col_idx])

    def set_header_value(self, col_idx: int, value: str) -> None:
        """Set header value at column index."""
        if col_idx < 0 or col_idx >= self.column_count():
            return
        old_cols = list(self._df.columns)
        old_cols[col_idx] = value
        self._df.columns = pd.Index(old_cols)

    def set_data(self, data: list[list[str]]) -> None:
        """Set new data (including header as first row)."""
        if data:
            self._df = pd.DataFrame(data[1:], columns=data[0])
        else:
            self._df = pd.DataFrame()

    def insert_row(self, row_idx: int) -> None:
        """Insert empty row at index."""
        new_row = pd.DataFrame([[""] * self.column_count()], columns=self._df.columns)
        if row_idx >= len(self._df):
            self._df = pd.concat([self._df, new_row], ignore_index=True)
        else:
            self._df = pd.concat(
                [self._df.iloc[:row_idx], new_row, self._df.iloc[row_idx:]], ignore_index=True
            )

    def delete_row(self, row_idx: int) -> None:
        """Delete row at index."""
        if row_idx < 0 or row_idx >= len(self._df):
            return
        self._df = self._df.drop(row_idx).reset_index(drop=True)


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
        data_frame: CsvDataFrame,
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
        self._undo_stack: list[tuple[int, int, str]] = []
        self._redo_stack: list[tuple[int, int, str]] = []
        self.cursor_type = "cell"
        self._data_frame = data_frame
        self._column_widths: list[int] = list(column_widths) if column_widths else []
        self._resizing_col: int | None = None
        self._resize_start_x: int = 0
        self._resize_start_width: int = 0
        self._load_data()

    @property
    def data_frame(self) -> CsvDataFrame:
        """Get the data frame."""
        return self._data_frame

    @property
    def data(self) -> list[list[str]]:
        """Get data rows (excluding header)."""
        return self._data_frame.data

    @property
    def header(self) -> list[str]:
        """Get header row."""
        return self._data_frame.header

    def set_data(self, data: list[list[str]]) -> None:
        """Set new data (including header as first row)."""
        self._data_frame.set_data(data)
        self._load_data()

    def _load_data(self) -> None:
        """Load data into the table."""
        self.clear(columns=True)
        if self._data_frame.df.empty:
            return

        header = self._data_frame.header
        for col_idx, label in enumerate(header):
            width = (
                self._column_widths[col_idx]
                if col_idx < len(self._column_widths)
                else self.DEFAULT_COLUMN_WIDTH
            )
            self.add_column(str(label), width=width)

        if not self._column_widths:
            self._column_widths = [self.DEFAULT_COLUMN_WIDTH] * len(header)
        elif len(self._column_widths) < len(header):
            self._column_widths.extend(
                [self.DEFAULT_COLUMN_WIDTH] * (len(header) - len(self._column_widths))
            )

        data_rows = self._data_frame.data
        for row_idx, row in enumerate(data_rows, start=1):
            styled_row = [self._styled_cell(str(val), col_idx) for col_idx, val in enumerate(row)]
            self.add_row(*styled_row, label=str(row_idx))

        if self.row_count > 0:
            self.cursor_coordinate = Coordinate(0, 0)

    def _styled_cell(self, value: str, column_index: int) -> Text:
        """Style a cell with column color."""
        color = ""
        if self._column_colors:
            color = self._column_colors[column_index % len(self._column_colors)]
        return Text(str(value), style=color or "")

    def _row_values_at(self, row_index: int) -> list[str]:
        """Get values for a row."""
        if row_index < 0 or row_index >= len(self.rows):
            return []
        row_key = self._row_locations.get_key(row_index)
        if row_key is None:
            return []
        values: list[str] = []
        for column in self.ordered_columns:
            cell = self.get_cell(row_key, column.key)
            if isinstance(cell, Text):
                values.append(cell.plain)
            else:
                values.append(str(cell))
        return values

    def get_row_values(self, row_index: int) -> list[str]:
        """Get values of a specific row."""
        return self._row_values_at(row_index)

    def _cell_plain(self, row: int, col: int) -> str:
        """Get plain text of a cell."""
        return self._data_frame.get_value(row, col)

    def _set_cell_value(self, row: int, col: int, value: str) -> None:
        """Set a cell value."""
        self._data_frame.set_value(row, col, value)

    def update_cell(self, row_key, column_key, value, *, update_width=False):
        """Override to track data changes when cells are updated."""
        super().update_cell(row_key, column_key, value, update_width=update_width)
        self._notify_data_changed()

    def _notify_data_changed(self) -> None:
        """Notify parent that data changed."""
        if self._data_change_callback is not None:
            self._data_change_callback()

    def on_mount(self) -> None:
        self._notify_data_changed()

    def watch_cursor_coordinate(self, old: Coordinate, new: Coordinate) -> None:
        super().watch_cursor_coordinate(old, new)
        self._notify_data_changed()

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
        """Move cursor to header row for editing."""
        if self._editing_cell is not None:
            self._commit_edit()
        # Move to first data row first (DataTable requires valid cursor)
        self.cursor_coordinate = Coordinate(0, 0)
        # Then set header editing mode
        self._editing_cell = Coordinate(-1, 0)
        self._edit_original = (
            self._data_frame.get_header_value(0) if self._data_frame.column_count() > 0 else ""
        )
        self._edit_buffer = self._edit_original

    def action_insert_row_below(self) -> None:
        """Insert a new empty row below the current cursor position."""
        if self._editing_cell is not None:
            self._commit_edit()
        if not self.rows:
            return
        cursor_row, cursor_col = self.cursor_coordinate
        insert_at = cursor_row + 1
        self._data_frame.insert_row(insert_at)
        self._undo_stack.append((-2, insert_at, "insert_row"))
        self._redo_stack.clear()
        self._load_data()
        self.cursor_coordinate = Coordinate(insert_at, cursor_col)
        self._notify_data_changed()

    def action_widen_column(self) -> None:
        """Widen the current column by 2 characters."""
        _, col = self.cursor_coordinate
        if 0 <= col < len(self._column_widths):
            self._column_widths[col] = min(self._column_widths[col] + 2, 80)
            self._load_data()
            self._save_widths_callback()

    def action_narrow_column(self) -> None:
        """Narrow the current column by 2 characters."""
        _, col = self.cursor_coordinate
        if 0 <= col < len(self._column_widths):
            self._column_widths[col] = max(self._column_widths[col] - 2, 3)
            self._load_data()
            self._save_widths_callback()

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
        """Begin cell editing."""
        # Check if we're already in header edit mode (set by action_move_to_header)
        if self._editing_cell is not None and self._editing_cell.row == -1:
            row, col = self._editing_cell
        else:
            row, col = self.cursor_coordinate
            # Allow row=-1 for header editing
            if row < -1 or row >= len(self.rows):
                return
        # Get header value if row is -1
        if row == -1:
            original = self._data_frame.get_header_value(col)
        else:
            original = self._cell_plain(row, col)
        self._editing_cell = Coordinate(row, col)
        self._edit_original = original
        if initial is None:
            self._edit_buffer = original
        else:
            self._edit_buffer = initial
            self._apply_edit_buffer()

    def _apply_edit_buffer(self) -> None:
        """Apply current buffer to cell."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        if row == -1:
            self._data_frame.set_header_value(col, self._edit_buffer)
            self._load_data()
            self._notify_data_changed()
        else:
            self._set_cell_value(row, col, self._edit_buffer)
            self._refresh_cell_display(row, col)

    def _commit_edit(self) -> None:
        """Commit current edit."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        previous = self._edit_original
        if row == -1:
            self._data_frame.set_header_value(col, self._edit_buffer)
            self._load_data()
            self._push_undo_header(col, previous)
            self._notify_data_changed()
        else:
            self._set_cell_value(row, col, self._edit_buffer)
            self._push_undo(row, col, previous)
        self._editing_cell = None

    def _cancel_edit(self) -> None:
        """Cancel current edit."""
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        if row == -1:
            self._data_frame.set_header_value(col, self._edit_original)
            self._load_data()
            self._notify_data_changed()
        else:
            self._set_cell_value(row, col, self._edit_original)
            self._refresh_cell_display(row, col)
        self._editing_cell = None

    def _push_undo_header(self, col: int, previous: str) -> None:
        """Push undo entry for header edit."""
        current = self._data_frame.get_header_value(col)
        if current != previous:
            self._undo_stack.append((-1, col, previous))
            self._redo_stack.clear()

    def _push_undo(self, row: int, col: int, previous: str) -> None:
        """Push undo entry."""
        if row == -1:
            self._push_undo_header(col, previous)
            return
        current = self._cell_plain(row, col)
        if current != previous:
            self._undo_stack.append((row, col, previous))
            self._redo_stack.clear()

    def _swap_cell_value(self, row: int, col: int, new_value: str, target_stack: list) -> None:
        """Swap cell value, pushing old value to target stack."""
        if row == -1:
            old = self._data_frame.get_header_value(col)
            self._data_frame.set_header_value(col, new_value)
            self._load_data()
        else:
            old = self._cell_plain(row, col)
            self._set_cell_value(row, col, new_value)
            self._refresh_cell_display(row, col)
        target_stack.append((row, col, old))

    def _refresh_cell_display(self, row: int, col: int) -> None:
        """Update the DataTable cell to reflect the data frame value."""
        row_key = self._row_locations.get_key(row)
        if row_key is None:
            return
        col_key = self.ordered_columns[col].key
        styled = self._styled_cell(self._cell_plain(row, col), col)
        self.update_cell(row_key, col_key, styled)

    def action_undo(self) -> None:
        """Undo last edit."""
        if self._editing_cell is not None:
            self._cancel_edit()
            return
        if not self._undo_stack:
            return
        row, col, previous = self._undo_stack.pop()
        if row == -2:
            self._data_frame.delete_row(col)
            self._redo_stack.append((-2, col, "insert_row"))
            self._load_data()
            self._notify_data_changed()
            return
        self._swap_cell_value(row, col, previous, self._redo_stack)
        self._notify_data_changed()

    def action_redo(self) -> None:
        """Redo last undone edit."""
        if not self._redo_stack:
            return
        row, col, value = self._redo_stack.pop()
        if row == -2:
            self._data_frame.insert_row(col)
            self._undo_stack.append((-2, col, "insert_row"))
            self._load_data()
            self._notify_data_changed()
            return
        self._swap_cell_value(row, col, value, self._undo_stack)
        self._notify_data_changed()

    def action_copy(self) -> None:
        """Copy current cell value to clipboard."""
        row, col = self.cursor_coordinate
        if row == -1:
            # Header row
            value = self._data_frame.get_header_value(col)
        else:
            value = self._cell_plain(row, col)
        try:
            pyperclip.copy(value)
        except PyperclipException:
            pass

    def action_cut(self) -> None:
        """Cut current cell value to clipboard."""
        row, col = self.cursor_coordinate
        if row == -1:
            value = self._data_frame.get_header_value(col)
        else:
            value = self._cell_plain(row, col)
        try:
            pyperclip.copy(value)
        except PyperclipException:
            pass
        self._start_edit()
        self._edit_buffer = ""
        self._apply_edit_buffer()

    def action_paste(self) -> None:
        """Paste clipboard content into current cell."""
        row, col = self.cursor_coordinate
        try:
            text = pyperclip.paste()
        except PyperclipException:
            return
        if row == -1:
            original = self._data_frame.get_header_value(col)
        else:
            original = self._cell_plain(row, col)
        self._start_edit()
        self._edit_buffer = text
        self._apply_edit_buffer()
        self._push_undo(row, col, original)
        self._editing_cell = None

    def on_key(self, event: events.Key) -> None:
        """Handle key events for cell editing."""
        if not self.rows:
            return

        if self._editing_cell is not None:
            if event.key == KeyEnum.ESCAPE:
                event.stop()
                event.prevent_default()
                self._cancel_edit()
                return
            if event.key == KeyEnum.ENTER:
                event.stop()
                event.prevent_default()
                self._commit_and_move(KeyEnum.ENTER)
                return
            if event.key == KeyEnum.TAB or event.key == KeyEnum.SHIFT_TAB:
                event.stop()
                event.prevent_default()
                self._commit_and_move(event.key)
                return
            if event.key == KeyEnum.BACKSPACE:
                event.stop()
                event.prevent_default()
                self._edit_buffer = self._edit_buffer[:-1]
                self._apply_edit_buffer()
                return
            if event.key == KeyEnum.DELETE:
                event.stop()
                event.prevent_default()
                self._edit_buffer = ""
                self._apply_edit_buffer()
                return
            if event.key == KeyEnum.ALT_ENTER:
                event.stop()
                event.prevent_default()
                self._commit_edit()
                self.action_insert_row_below()
                return
            if event.character is not None and len(event.character) == 1:
                event.stop()
                event.prevent_default()
                if self.cursor_coordinate != self._editing_cell:
                    self._commit_edit()
                    self._start_edit(initial=event.character)
                else:
                    self._edit_buffer += event.character
                    self._apply_edit_buffer()
                return

        if not self._editing_cell:
            if event.key == KeyEnum.ENTER:
                event.stop()
                event.prevent_default()
                self._commit_and_move(KeyEnum.ENTER)
                return

            if event.key == KeyEnum.TAB or event.key == KeyEnum.SHIFT_TAB:
                event.stop()
                event.prevent_default()
                self._commit_and_move(event.key)
                return

            if event.key == KeyEnum.BACKSPACE:
                event.stop()
                event.prevent_default()
                row, col = self.cursor_coordinate
                if row >= 0:
                    self._set_cell_value(row, col, "")
                    self._refresh_cell_display(row, col)
                return

            if event.key == KeyEnum.DELETE:
                event.stop()
                event.prevent_default()
                row, col = self.cursor_coordinate
                if row == -1:
                    previous = self._data_frame.get_header_value(col)
                    self._data_frame.set_header_value(col, "")
                    self._push_undo_header(col, previous)
                else:
                    previous = self._cell_plain(row, col)
                    self._set_cell_value(row, col, "")
                    self._push_undo(row, col, previous)
                self._refresh_cell_display(row, col)
                return

            if event.key == KeyEnum.ALT_ENTER:
                event.stop()
                event.prevent_default()
                self.action_insert_row_below()
                return

            if event.character is not None and len(event.character) == 1:
                event.stop()
                event.prevent_default()
                if self._editing_cell is not None and self.cursor_coordinate != self._editing_cell:
                    self._commit_edit()
                self._start_edit(initial=event.character)
                return

    @property
    def column_widths(self) -> list[int]:
        return list(self._column_widths)

    @column_widths.setter
    def column_widths(self, widths: list[int]) -> None:
        self._column_widths = list(widths)
        self._load_data()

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
            self._column_widths[self._resizing_col] = new_width
            self._load_data()

    def _save_widths_callback(self) -> None:
        if self._save_widths is not None:
            self._save_widths()


class CsvRawEditor(TextArea):
    """Raw CSV text view with column-based coloring."""

    _ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

    BINDINGS = TextArea.BINDINGS + [
        Binding(KeyEnum.ALT_LEFT, "cursor_word_left", show=False),
        Binding(KeyEnum.ALT_RIGHT, "cursor_word_right", show=False),
        Binding(KeyEnum.ALT_SHIFT_LEFT, "cursor_word_left", show=False),
        Binding(KeyEnum.ALT_SHIFT_RIGHT, "cursor_word_right", show=False),
        Binding(KeyEnum.ALT_BACKSPACE, "delete_word_left", show=False, priority=True),
        Binding(KeyEnum.ALT_DELETE, "delete_word_right", show=False, priority=True),
        Binding(KeyEnum.CTRL_A, "select_all", show=False, priority=True),
        Binding(KeyEnum.SUPER_A, "select_all", show=False, priority=True),
        Binding(KeyEnum.CTRL_W, "request_close_tab", show=False, priority=True),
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
        self._undo_stack: list[tuple[int, int, str]] = []
        self._redo_stack: list[tuple[int, int, str]] = []
        super().__init__(
            text,
            id=_id,
            classes=classes,
            show_line_numbers=True,
        )
        self._delimiter = delimiter
        self._column_colors = column_colors or []
        self.cursor_blink = False

    @property
    def delimiter(self) -> str:
        """Get delimiter."""
        return self._delimiter

    def get_data(self) -> list[list[str]]:
        """Parse text into 2D list of strings."""
        if not self.text.strip():
            return []
        lines = self.text.split("\n")
        rows = []
        for line in lines:
            if line:
                row = self._parse_csv_line(line)
                rows.append(row)
        return rows

    def _parse_csv_line(self, line: str) -> list[str]:
        """Parse a single CSV line respecting quotes."""
        reader = csv.reader(io.StringIO(line), delimiter=self._delimiter)
        try:
            values = list(reader)[0]
            # Strip ANSI color codes from values
            return [self._strip_ansi(val) for val in values]
        except (csv.Error, IndexError):
            return [self._strip_ansi(line)]

    def _strip_ansi(self, text: str) -> str:
        return self._ANSI_RE.sub("", text)

    def set_data(self, data: list[list[str]]) -> None:
        """Set text from 2D data list."""
        lines = []
        for row in data:
            lines.append(self._delimiter.join(row))
        self.text = "\n".join(lines)

    def _notify_data_changed(self) -> None:
        """Notify parent that data changed."""
        if self._data_change_callback is not None:
            self._data_change_callback()

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """Handle text changes."""
        self._notify_data_changed()

    def action_request_close_tab(self) -> None:
        """Request parent app to close this tab."""
        if hasattr(self.app, "action_close_tab"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            self.app.action_close_tab()  # pyright: ignore[reportAttributeAccessIssue]


class CsvEditor(Container):
    """CSV editor with toggle between grid and raw text views.

    Features:
    - Ctrl+, toggles between tabular (grid) and raw text views
    - Both views are editable
    - Changes sync between views
    - Column colors from theme in both views
    - Header row is editable
    """

    BINDINGS = [
        Binding(KeyEnum.CTRL_COMMA, "toggle_view", "Toggle CSV View", show=True),
    ]

    def __init__(
        self,
        initial_data: list[list[str]] | None = None,
        *,
        file_path: Path | None = None,
        delimiter: str = ",",
        column_widths: list[int] | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(id=_id, classes=classes)
        self.file_path = file_path
        self._delimiter = delimiter
        self._column_widths: list[int] | None = list(column_widths) if column_widths else None
        # _data includes header row at index 0
        self._data = list(initial_data) if initial_data else []
        self._dirty = False
        self._initial_data: list[list[str]] = []
        self._current_view: str = "grid"

        csv_theme = load_csv_theme()
        column_colors = csv_theme.get("column_colors", [])
        self._column_colors: list[str] = column_colors if isinstance(column_colors, list) else []

        self._grid: CsvGrid | None = None
        self._raw_editor: CsvRawEditor | None = None
        self._undo_stack: list[tuple[int, int, str]] = []
        self._redo_stack: list[tuple[int, int, str]] = []

        if self._data:
            self._initial_data = [list(row) for row in self._data]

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

    def _get_grid(self) -> CsvGrid:
        """Get or create grid view."""
        if self._grid is None:
            data_frame = CsvDataFrame(self._data)
            self._grid = CsvGrid(
                data_frame,
                column_colors=self._column_colors,
                column_widths=self._column_widths,
            )
            self._grid._data_change_callback = self._on_data_changed
            self._grid._undo_stack = self._undo_stack
            self._grid._redo_stack = self._redo_stack
            self._grid._save_widths = self._save_column_widths
        else:
            self._grid.set_data(self._data)
        return self._grid

    def _save_column_widths(self) -> None:
        """Persist column widths to config."""
        if self._grid and self._grid.column_widths:
            self._column_widths = self._grid.column_widths
        if hasattr(self.app, "config_manager") and self._column_widths:
            file_path = self.file_path
            if file_path:
                # TODO(document-model-and-messages): replace duck-typed app access with messages
                self.app.config_manager.set_column_widths(  # pyright: ignore[reportAttributeAccessIssue]
                    str(file_path.resolve()), self._column_widths
                )

    def _get_raw_editor(self) -> CsvRawEditor:
        """Get or create raw editor view."""
        if self._raw_editor is None:
            text = self._format_raw_text()
            self._raw_editor = CsvRawEditor(
                text,
                delimiter=self._delimiter,
                column_colors=self._column_colors,
            )
            self._raw_editor._data_change_callback = self._on_data_changed
            self._raw_editor._undo_stack = self._undo_stack
            self._raw_editor._redo_stack = self._redo_stack
        return self._raw_editor

    @property
    def dirty(self) -> bool:
        """Check if there are unsaved changes."""
        return self._dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        """Set dirty state."""
        self._dirty = value

    @property
    def data(self) -> list[list[str]]:
        """Get current data rows (excluding header)."""
        if self._current_view == "grid" and self._grid:
            return self._grid.data
        elif self._raw_editor:
            # raw data includes header, strip it for consistency
            raw_data = self._raw_editor.get_data()
            return raw_data[1:] if len(raw_data) > 1 else []
        return self._data[1:] if len(self._data) > 1 else []

    @property
    def header(self) -> list[str]:
        """Get current header row."""
        if self._current_view == "grid" and self._grid:
            return self._grid.header
        elif self._raw_editor:
            raw_data = self._raw_editor.get_data()
            return raw_data[0] if raw_data else []
        return self._data[0] if self._data else []

    @property
    def delimiter(self) -> str:
        """Get delimiter."""
        return self._delimiter

    @delimiter.setter
    def delimiter(self, value: str) -> None:
        """Set delimiter and update views."""
        self._delimiter = value
        if self._raw_editor:
            self._raw_editor._delimiter = value

    def _format_raw_text(self) -> str:
        """Format data as raw CSV text (plain text for editing)."""
        if not self._data:
            return ""
        lines = []
        for row in self._data:
            lines.append(self._delimiter.join(row))
        return "\n".join(lines)

    def _on_data_changed(self) -> None:
        """Handle data changes from child views."""
        if self._current_view == "grid" and self._grid:
            # Sync from grid to _data (grid includes header at index 0)
            self._data = [self._grid.header] + self._grid.data
        elif self._current_view == "raw" and self._raw_editor:
            self._data = self._raw_editor.get_data()
        self._update_dirty_state()

    def _update_dirty_state(self) -> None:
        """Update dirty state based on data comparison."""
        current_data = self._data
        initial_data = self._initial_data
        is_dirty = current_data != initial_data
        if is_dirty and not self._dirty:
            self._dirty = True
            self._notify_change()
        elif not is_dirty and self._dirty:
            self._dirty = False
            self._notify_change()

    def _notify_change(self) -> None:
        """Notify app of dirty state change."""
        app = self.app
        if hasattr(app, "update_tab_label"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            app.update_tab_label(self)  # pyright: ignore[reportAttributeAccessIssue]

    def mark_saved(self) -> None:
        """Mark current state as saved."""
        self._initial_data = [list(row) for row in self._data]
        self._dirty = False
        self._notify_change()

    def action_toggle_view(self) -> None:
        """Toggle between grid and raw views (Ctrl+,)."""
        self._sync_data_to_source()

        # Preserve undo/redo stacks before destroying current view
        if self._current_view == "grid" and self._grid:
            self._undo_stack = self._grid._undo_stack
            self._redo_stack = self._grid._redo_stack
        elif self._current_view == "raw" and self._raw_editor:
            self._undo_stack = self._raw_editor._undo_stack
            self._redo_stack = self._raw_editor._redo_stack

        if self._current_view == "grid":
            self._current_view = "raw"
        else:
            self._current_view = "grid"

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

    def _sync_data_to_source(self) -> None:
        """Sync current data to the other view's data source."""
        if self._current_view == "grid" and self._raw_editor:
            self._data = self._raw_editor.get_data()
        elif self._current_view == "raw" and self._grid:
            self._data = [self._grid.header] + self._grid.data

    def to_csv_text(self) -> str:
        """Get CSV content as text."""
        if self._current_view == "raw" and self._raw_editor:
            return self._raw_editor.text
        return self._format_raw_text()

    def set_csv_text(self, text: str) -> None:
        """Load CSV content from text."""
        if not text.strip():
            self._data = []
            return

        lines = text.split("\n")
        self._data = []
        for line in lines:
            if line:
                reader = csv.reader(io.StringIO(line), delimiter=self._delimiter)
                try:
                    row = list(reader)[0]
                    self._data.append(row)
                except (csv.Error, IndexError):
                    self._data.append([line])

        self._initial_data = [list(row) for row in self._data]
        self.refresh(recompose=True)
