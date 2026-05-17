from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pyperclip
# noinspection PyUnresolvedReferences
from pyperclip import PyperclipException  # type: ignore[attr-defined]
from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.coordinate import Coordinate
from textual.widgets import DataTable, TextArea
# noinspection PyProtectedMember
from textual.widgets._text_area import get_language  # noqa: PLC2701

from editing.assistants import (
    EnvAssistant,
    JsonAssistant,
    MarkdownAssistant,
    PairsAssistant,
)
from editing.language_detector import LanguageDetector
from editing.text_utils import TextUtils
from theme.theme_manager import build_text_area_theme, load_csv_theme

if TYPE_CHECKING:
    # Avoid circular import for type hints
    pass


class EditorTextArea(TextArea):
    """Enhanced TextArea with language-specific editing assistants."""

    # Tree-sitter queries for custom highlighting
    MARKDOWN_LEVEL_QUERY = """
(atx_heading (atx_h1_marker) @heading1.marker (inline) @heading1)
(atx_heading (atx_h2_marker) @heading2.marker (inline) @heading2)
(atx_heading (atx_h3_marker) @heading3.marker (inline) @heading3)
(atx_heading (atx_h4_marker) @heading4.marker (inline) @heading4)
(atx_heading (atx_h5_marker) @heading5.marker (inline) @heading5)
(atx_heading (atx_h6_marker) @heading6.marker (inline) @heading6)

(setext_heading (paragraph) @heading1 (setext_h1_underline) @heading1.marker)
(setext_heading (paragraph) @heading2 (setext_h2_underline) @heading2.marker)

[
  (link_title)
  (indented_code_block)
  (fenced_code_block)
] @text.literal

[(fenced_code_block_delimiter)] @punctuation.delimiter

(code_fence_content) @none

[(link_destination)] @link.uri
[(link_label)] @link.label

[
  (list_marker_plus)
  (list_marker_minus)
  (list_marker_star)
  (list_marker_dot)
  (list_marker_parenthesis)
  (thematic_break)
] @list.marker

[
  (block_continuation)
  (block_quote_marker)
] @punctuation.special

[(backslash_escape)] @string.escape
"""

    ENV_HIGHLIGHT_QUERY = """
(comment) @comment

(variable_assignment
  (variable_name) @env.key)

(number) @number
(string) @string
(raw_string) @string
"""

    BINDINGS = [
        *TextArea.BINDINGS,
        Binding("ctrl+a", "select_all", show=False, priority=True),
        Binding("ctrl+d", "duplicate_selection_or_line", show=False, priority=True),
        Binding("super+a", "select_all", show=False, priority=True),
        Binding("super+c", "copy", show=False, priority=True),
        Binding("super+x", "cut", show=False, priority=True),
        Binding("super+v", "paste", show=False, priority=True),
        Binding("ctrl+w", "request_close_tab", show=False, priority=True),
        Binding("ctrl+backspace", "delete_word_left", show=False, priority=True),
        Binding("ctrl+delete", "delete_word_right", show=False, priority=True),
        Binding("alt+backspace", "delete_word_left", show=False, priority=True),
        Binding("alt+delete", "delete_word_right", show=False, priority=True),
        Binding("shift+left", "cursor_left(True)", show=False, priority=True),
        Binding("shift+right", "cursor_right(True)", show=False, priority=True),
        Binding("shift+up", "cursor_up(True)", show=False, priority=True),
        Binding("shift+down", "cursor_down(True)", show=False, priority=True),
        Binding("ctrl+left", "cursor_word_left", show=False, priority=True),
        Binding("ctrl+right", "cursor_word_right", show=False, priority=True),
        Binding("ctrl+shift+left", "cursor_word_left(True)", show=False, priority=True),
        Binding("ctrl+shift+right", "cursor_word_right(True)", show=False, priority=True),
        Binding("alt+left", "cursor_word_left", show=False, priority=True),
        Binding("alt+right", "cursor_word_right", show=False, priority=True),
        Binding("alt+shift+left", "cursor_word_left(True)", show=False, priority=True),
        Binding("alt+shift+right", "cursor_word_right(True)", show=False, priority=True),
    ]

    def __init__(
        self,
        text: str = "",
        *,
        file_path: Path | None = None,
        language: str | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ):
        # Detect language from file path if not explicitly provided
        if language is None and file_path is not None:
            language = LanguageDetector.detect_language(file_path)

        # ENV mode uses bash parser with custom query
        env_mode = language == "env"
        init_language = "bash" if env_mode else language

        super().__init__(text, language=init_language, id=_id, classes=classes)

        # Editor configuration
        self.cursor_blink = False
        self.tab_behavior = "indent"
        self.indent_type = "spaces"
        self.file_path = file_path

        # Dirty state tracking
        self._dirty = False
        self._initial_text = text

        # Query registration flags
        self._markdown_query_registered = False
        self._env_query_registered = False

        # Cursor move callback
        self._on_cursor_move = None
        
        # Optional: CSV source viewer (used when viewing CSV in raw text mode)
        self._csv_source_viewer: CsvViewer | None = None
        
        # Optional: Untitled name for new files
        self.untitled_name: str | None = None

        # Apply custom theme
        vg_theme = build_text_area_theme()
        self.register_theme(vg_theme)
        self.theme = "vg_notebook"

        # Register custom queries for special languages
        if self.language == "markdown":
            self._ensure_markdown_query_registered()
        if env_mode:
            self._ensure_env_query_registered()
            self.language = "env"

        # Initialize editing assistants
        self._pairs_assistant = PairsAssistant(self)
        self._json_assistant = JsonAssistant(self)
        self._markdown_assistant = MarkdownAssistant(self)
        self._env_assistant = EnvAssistant(self)

    def _on_mount(self, event: events.Mount) -> None:
        """Initialize text after mount."""
        super()._on_mount(event)
        self._initial_text = self.text

    def watch_cursor_coordinate(self, _old: Coordinate, _new: Coordinate) -> None:
        """Notify cursor move callback when cursor moves."""
        # Note: TextArea doesn't define this watcher, so we don't call super()
        if self._on_cursor_move is not None:
            self._on_cursor_move()

    # ==================== Dirty State Management ====================

    @property
    def dirty(self) -> bool:
        """Check if editor has unsaved changes."""
        return self._dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        """Set dirty state explicitly."""
        self._dirty = value

    def _on_text_area_changed(self, _event: TextArea.Changed) -> None:
        """Update dirty state when text changes."""
        new_dirty = self.text != self._initial_text
        if new_dirty != self._dirty:
            self._dirty = new_dirty
            app = self.app
            if hasattr(app, "update_tab_label"):
                app.update_tab_label(self)

    def mark_saved(self) -> None:
        """Mark current text as saved (resets dirty state)."""
        self._initial_text = self.text
        self._dirty = False
        app = self.app
        if hasattr(app, "update_tab_label"):
            app.update_tab_label(self)

    # ==================== CSV Source Viewer ====================

    @property
    def csv_source_viewer(self):
        """Get the CSV viewer associated with this editor (if viewing CSV as text).
        
        Returns:
            CsvViewer or None
        """
        return self._csv_source_viewer

    @csv_source_viewer.setter
    def csv_source_viewer(self, viewer) -> None:
        """Set the CSV viewer associated with this editor.
        
        Args:
            viewer: CsvViewer instance or None
        """
        self._csv_source_viewer = viewer

    # ==================== Clipboard Actions ====================

    def action_copy(self) -> None:
        """Copy selection to system clipboard."""
        try:
            selected = self.selected_text
            if selected:
                pyperclip.copy(selected)
        except PyperclipException:
            # Clipboard access failed (e.g., no clipboard mechanism available)
            # Fall back to TextArea's default copy behavior
            super().action_copy()

    def action_cut(self) -> None:
        """Cut selection to system clipboard."""
        try:
            selected = self.selected_text
            if selected:
                pyperclip.copy(selected)
        except PyperclipException:
            # Clipboard access failed - still perform the cut operation
            pass
        super().action_cut()

    def action_paste(self) -> None:
        """Paste from system clipboard."""
        try:
            text = pyperclip.paste()
            if text:
                start, end = self.selection
                self.replace(text, start, end)
                return
        except PyperclipException:
            # Clipboard access failed - fall back to default paste
            pass
        super().action_paste()

    def action_request_close_tab(self) -> None:
        """Request parent app to close this tab."""
        if hasattr(self.app, "action_close_tab"):
            self.app.action_close_tab()

    # ==================== Editing Actions ====================

    def action_duplicate_selection_or_line(self) -> None:
        """Duplicate current selection or entire line."""
        start, end = self.selection
        ordered_start, ordered_end = TextUtils.ordered_locations(start, end)

        # Duplicate selection
        if ordered_start != ordered_end:
            selected_text = self.selected_text
            self.replace(
                selected_text,
                ordered_end,
                ordered_end,
                maintain_selection_offset=False,
            )
            dup_end = TextUtils.advance_location(ordered_end, selected_text)
            self.selection = (ordered_end, dup_end)
            return

        # Duplicate entire line
        row, col = self.cursor_location
        line = self.document.get_line(row)
        insert_at = (row, len(line))
        self.replace(
            "\n" + line,
            insert_at,
            insert_at,
            maintain_selection_offset=False,
        )
        self.cursor_location = (row + 1, col)

    # ==================== Key Event Handling ====================

    async def _on_key(self, event: events.Key) -> None:
        """Handle key events with language-specific assistance."""
        if self.read_only:
            await super()._on_key(event)
            return

        # Language-specific handling (before pairs for JSON special cases)
        if self.language == "env":
            if await self._env_assistant.handle_key(event):
                return

        if self.language == "markdown":
            if await self._markdown_assistant.handle_key(event):
                return

        if self.language == "json":
            # Handle JSON-specific wrapping first (before pairs assistant)
            typed_char = self._get_typed_char_for_json(event)
            if typed_char in {'"', "'"}:
                start, end = self.selection
                if start != end:
                    if await self._handle_json_wrap_selection(event, typed_char):
                        return

            # Then handle other JSON features (quote+colon, blocks, etc.)
            if await self._json_assistant.handle_key(event):
                return

        # Generic auto-pair handling (after language-specific)
        if await self._pairs_assistant.handle_key(event):
            return

        # Default handling
        await super()._on_key(event)

    async def _handle_json_wrap_selection(
        self,
        event: events.Key,
        typed_char: str,
    ) -> bool:
        """Handle wrapping selection with quotes in JSON mode."""
        start, end = self.selection
        ordered_start, ordered_end = TextUtils.ordered_locations(start, end)
        selected_text = self.get_text_range(ordered_start, ordered_end)

        handled, new_start, new_end = (
            await self._json_assistant.handle_wrap_selection(
                event,
                typed_char,
                ordered_start,
                ordered_end,
                selected_text,
            )
        )

        return handled

    @staticmethod
    def _get_typed_char_for_json(event: events.Key) -> str | None:
        """Extract typed character for JSON context."""
        if event.character is not None:
            return event.character
        if len(event.key) == 1:
            return event.key
        fallback = {"quotation_mark": '"', "apostrophe": "'"}
        return fallback.get(event.key)

    # ==================== Language Detection & Setup ====================

    def set_language_for_path(self, file_path: Path) -> None:
        """Update language based on new file path (after save)."""
        language = LanguageDetector.detect_language(file_path)
        if language == "markdown":
            self._ensure_markdown_query_registered()
        if language == "env":
            self._ensure_env_query_registered()
        self.language = language

    def _ensure_markdown_query_registered(self) -> None:
        """Register custom Markdown highlighting query."""
        if self._markdown_query_registered:
            return
        self.register_language(
            "markdown",
            get_language("markdown"),
            self.MARKDOWN_LEVEL_QUERY,
        )
        self.update_highlight_query("markdown", self.MARKDOWN_LEVEL_QUERY)
        self._markdown_query_registered = True

    def _ensure_env_query_registered(self) -> None:
        """Register custom ENV highlighting query."""
        if self._env_query_registered:
            return
        self.register_language(
            "env",
            get_language("bash"),
            self.ENV_HIGHLIGHT_QUERY,
        )
        self.update_highlight_query("env", self.ENV_HIGHLIGHT_QUERY)
        self._env_query_registered = True

    # ==================== Compatibility Layer for Tests ====================
    # These methods delegate to the assistants for backward compatibility

    # Language detection
    AUTO_CLOSE_PAIRS = PairsAssistant.AUTO_CLOSE_PAIRS

    @staticmethod
    def _is_env_filename(name: str) -> bool:
        return LanguageDetector.is_env_filename(name)

    @staticmethod
    def _detect_language_for_path(file_path: Path) -> str | None:
        return LanguageDetector.detect_language(file_path)

    # Text utilities
    @staticmethod
    def _line_indent(line: str) -> str:
        return TextUtils.line_indent(line)

    @staticmethod
    def _advance_location(start: tuple[int, int], text: str) -> tuple[int, int]:
        return TextUtils.advance_location(start, text)

    @staticmethod
    def _ordered_locations(
        loc_a: tuple[int, int],
        loc_b: tuple[int, int],
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        return TextUtils.ordered_locations(loc_a, loc_b)

    # Pairs assistant methods
    def _should_delete_empty_pair_on_backspace(self, line: str, col: int) -> bool:
        return self._pairs_assistant.should_delete_empty_pair(line, col)

    def _wrap_selection_with_pair(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        opening: str,
        closing: str,
        selected_text: str | None = None,
    ) -> None:
        ordered_start, ordered_end = TextUtils.ordered_locations(start, end)
        if selected_text is None:
            selected_text = self.get_text_range(ordered_start, ordered_end)
        self.replace(
            opening + selected_text + closing,
            ordered_start,
            ordered_end,
            maintain_selection_offset=False,
        )
        new_start = TextUtils.advance_location(ordered_start, opening)
        new_end = TextUtils.advance_location(new_start, selected_text)
        self.selection = (new_start, new_end)

    # JSON assistant methods
    def _is_json_key_closing_quote(self, line: str, col: int, quote_char: str) -> bool:
        return self._json_assistant.is_key_closing_quote(line, col, quote_char)

    def _insert_json_colon_after_key(self, row: int, col: int) -> None:
        self._json_assistant.insert_colon_after_key(row, col)

    def _should_insert_json_comma_on_enter(self, line: str, col: int) -> bool:
        return self._json_assistant.should_insert_comma_on_enter(line, col)

    def _should_insert_colon_on_manual_json_closing_quote(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        return self._json_assistant.should_insert_colon_on_manual_closing_quote(
            line, col, quote_char
        )

    def _should_insert_json_key_pair_with_colon(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        return self._json_assistant.should_insert_key_pair_with_colon(
            line, col, quote_char
        )

    def _json_prefix_allows_key(self, prefix: str) -> bool:
        return self._json_assistant.json_prefix_allows_key(prefix)

    def _should_insert_colon_after_wrapped_json_selection(
        self,
        line: str,
        start_col: int,
        end_col: int,
        quote_char: str,
    ) -> bool:
        return self._json_assistant.should_insert_colon_after_wrapped_selection(
            line, start_col, end_col, quote_char
        )

    def _json_block_indentation(self, line: str) -> tuple[str, str]:
        return self._json_assistant.get_block_indentation(line)

    # Markdown assistant methods
    def _list_continuation_for_line(self, line: str) -> str | None:
        return self._markdown_assistant.get_list_continuation(line)

    def _is_empty_list_item_line(self, line: str) -> bool:
        return self._markdown_assistant.is_empty_list_item(line)

    def _should_expand_markdown_fence(self, line: str, col: int) -> bool:
        return self._markdown_assistant.should_expand_fence(line, col)

    def _typed_char_from_event(self, event: events.Key) -> str | None:
        # Try JSON-specific fallback first
        if self.language == "json":
            result = JsonAssistant.get_typed_char(event)
            if result is not None:
                return result
        # Then try markdown
        return self._markdown_assistant.get_typed_char(event)

    # ENV assistant methods
    def _should_insert_env_equals_on_enter(self, line: str, col: int) -> bool:
        return self._env_assistant.should_insert_equals_on_enter(line, col)

    def _should_insert_env_equals_on_space(self, line: str, col: int) -> bool:
        return self._env_assistant.should_insert_equals_on_space(line, col)


class CsvViewer(DataTable):
    """Editable CSV viewer with undo/redo support."""

    BINDINGS = [
        Binding("ctrl+c", "copy", "Copy", show=True),
        Binding("ctrl+v", "paste", "Paste", show=True),
        Binding("ctrl+z", "undo", "Undo", show=True),
        Binding("ctrl+y", "redo", "Redo", show=True),
        Binding("enter", "edit_cell", "Edit", show=False),
        Binding("f2", "edit_cell", "Edit", show=False),
        Binding("tab", "cursor_right", show=False),
        Binding("shift+tab", "cursor_left", show=False),
    ]

    def __init__(
        self,
        rows: list[list[str]],
        *,
        file_path: Path | None = None,
        delimiter: str = ",",
        _id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(show_header=True, id=_id, classes=classes)
        self.file_path = file_path
        self.delimiter = delimiter
        self._dirty = False
        self._initial_rows: list[list[str]] = []
        self._csv_theme = load_csv_theme()
        self._column_colors = self._csv_theme["column_colors"]
        self._cursor_row_style = self._csv_theme["cursor_row"]
        self._header_cache: list[str] = []
        self._editing_cell: Coordinate | None = None
        self._edit_buffer = ""
        self._edit_original = ""
        self._undo_stack: list[tuple[Coordinate, str]] = []
        self._redo_stack: list[tuple[Coordinate, str]] = []
        self.cursor_type = "cell"
        self._load_rows(rows)

    def set_delimiter(self, delimiter: str) -> None:
        self.delimiter = delimiter

    @property
    def dirty(self) -> bool:
        return self._dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        self._dirty = value

    @property
    def total_rows(self) -> int:
        return len(self.rows)

    def mark_saved(self) -> None:
        self._initial_rows = [self._row_values_at(i) for i in range(len(self.rows))]
        self._dirty = False
        app = self.app
        if hasattr(app, "update_tab_label"):
            app.update_tab_label(self)

    def _load_rows(self, rows: list[list[str]]) -> None:
        self.clear(columns=True)
        if not rows:
            return

        max_cols = max((len(row) for row in rows), default=0)
        if max_cols == 0:
            max_cols = 1

        header = list(rows[0])
        if len(header) < max_cols:
            header += [""] * (max_cols - len(header))
        self._header_cache = header

        for index, label in enumerate(header):
            self.add_column(str(label))

        self._initial_rows = []
        for row in rows[1:]:
            row_values = list(row)
            if len(row_values) < max_cols:
                row_values += [""] * (max_cols - len(row_values))
            self._initial_rows.append(list(row_values))
            styled_row = [
                self._styled_cell(value, col_index)
                for col_index, value in enumerate(row_values)
            ]
            self.add_row(*styled_row)

        if self.total_rows > 0:
            self.cursor_coordinate = Coordinate(0, 0)

    def _styled_cell(self, value: str, column_index: int) -> Text:
        color = ""
        if self._column_colors:
            color = self._column_colors[column_index % len(self._column_colors)]
        return Text(str(value), style=color if color else None)

    def _row_values_at(self, row_index: int) -> list[str]:
        if row_index < 0 or row_index >= len(self.rows):
            return []
        row_key = self._row_locations.get_key(row_index)
        values: list[str] = []
        for column in self.ordered_columns:
            cell = self.get_cell(row_key, column.key)
            if isinstance(cell, Text):
                values.append(cell.plain)
            else:
                values.append(str(cell))
        return values

    def get_row_values(self, row_index: int) -> list[str]:
        """Get the values of a specific row.
        
        Args:
            row_index: The row index
            
        Returns:
            List of string values for the row
        """
        return self._row_values_at(row_index)

    def _update_dirty_state(self) -> None:
        if self.total_rows == 0:
            self._dirty = False
            return
        for index in range(len(self.rows)):
            current = self._row_values_at(index)
            if index >= len(self._initial_rows) or current != self._initial_rows[index]:
                if not self._dirty:
                    self._dirty = True
                    app = self.app
                    if hasattr(app, "update_tab_label"):
                        app.update_tab_label(self)
                return
        if self._dirty:
            self._dirty = False
            app = self.app
            if hasattr(app, "update_tab_label"):
                app.update_tab_label(self)

    def _notify_status(self) -> None:
        app = self.app
        if hasattr(app, "update_csv_status"):
            app.update_csv_status(self)

    def on_mount(self) -> None:
        self._notify_status()

    def watch_cursor_coordinate(self, _old: Coordinate, _new: Coordinate) -> None:
        super().watch_cursor_coordinate(_old, _new)
        self._notify_status()

    def action_edit_cell(self) -> None:
        self._start_edit()

    def action_copy(self) -> None:
        """Copy current cell value to clipboard."""
        try:
            row, col = self.cursor_coordinate
            if row < 0:
                return
            value = self._cell_plain(row, col)
            if value:
                pyperclip.copy(value)
        except PyperclipException:
            # Clipboard not available - silently fail
            pass

    def action_cut(self) -> None:
        try:
            self.action_copy()
        finally:
            row, col = self.cursor_coordinate
            if row < 0:
                return
            self._set_cell_value(row, col, "")

    def action_paste(self) -> None:
        """Paste clipboard content into cells."""
        try:
            content = pyperclip.paste()
            if content:
                self._paste_block(content)
        except PyperclipException:
            # Clipboard not available - silently fail
            pass

    def _paste_block(self, content: str) -> None:
        rows = [line.split("\t") for line in content.splitlines()]
        if not rows:
            return
        start_row, start_col = self.cursor_coordinate
        if start_row < 0:
            start_row = 0
        for r_offset, row in enumerate(rows):
            row_index = start_row + r_offset
            if row_index >= self.total_rows:
                break
            for c_offset, value in enumerate(row):
                col_index = start_col + c_offset
                if col_index >= len(self.ordered_columns):
                    break
                self._set_cell_value(row_index, col_index, value)

    def _start_edit(self, initial: str | None = None) -> None:
        row, col = self.cursor_coordinate
        if row < 0:
            return
        original = self._cell_plain(row, col)
        self._editing_cell = Coordinate(row, col)
        self._edit_original = original
        if initial is None:
            self._edit_buffer = original
        else:
            self._edit_buffer = initial
            self._apply_edit_buffer()

    def _apply_edit_buffer(self) -> None:
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        self._set_cell_value(row, col, self._edit_buffer)

    def _commit_edit(self) -> None:
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        previous = self._edit_original
        self._set_cell_value(row, col, self._edit_buffer)
        self._push_undo(Coordinate(row, col), previous)
        self._editing_cell = None

    def _cancel_edit(self) -> None:
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        self._set_cell_value(row, col, self._edit_original)
        self._editing_cell = None

    def _set_cell_value(self, row: int, col: int, value: str) -> None:
        if row < 0 or row >= len(self.rows) or col < 0 or col >= len(self.ordered_columns):
            return
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(value, col),
            update_width=True,
        )
        self._update_dirty_state()

    def _cell_plain(self, row: int, col: int) -> str:
        if row < 0 or row >= len(self.rows) or col < 0 or col >= len(self.ordered_columns):
            return ""
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        cell = self.get_cell(row_key, column_key)
        return cell.plain if isinstance(cell, Text) else str(cell)

    def on_key(self, event: events.Key) -> None:
        if self.total_rows == 0:
            return
        if self._editing_cell is not None:
            if event.key == "escape":
                event.stop()
                event.prevent_default()
                self._cancel_edit()
                return
            if event.key == "enter":
                event.stop()
                event.prevent_default()
                self._commit_edit()
                return
            if event.key == "backspace":
                event.stop()
                event.prevent_default()
                self._edit_buffer = self._edit_buffer[:-1]
                self._apply_edit_buffer()
                return
            if event.character is not None and len(event.character) == 1:
                event.stop()
                event.prevent_default()
                self._edit_buffer += event.character
                self._apply_edit_buffer()
                return
            return

        if event.key == "delete":
            event.stop()
            event.prevent_default()
            row, col = self.cursor_coordinate
            if row >= 0:
                self._set_cell_value(row, col, "")
            return

        if event.key == "enter":
            event.stop()
            event.prevent_default()
            self._start_edit()
            return

        if event.key == "backspace":
            event.stop()
            event.prevent_default()
            row, col = self.cursor_coordinate
            if row >= 0:
                self._set_cell_value(row, col, "")
            return

        if event.character is not None and len(event.character) == 1:
            event.stop()
            event.prevent_default()
            self._start_edit(initial=event.character)
            return

    def action_undo(self) -> None:
        if not self._undo_stack:
            return
        coordinate, previous = self._undo_stack.pop()
        row, col = coordinate
        current = self._cell_plain(row, col)
        self._set_cell_value(row, col, previous)
        self._redo_stack.append((coordinate, current))

    def action_redo(self) -> None:
        if not self._redo_stack:
            return
        coordinate, value = self._redo_stack.pop()
        row, col = coordinate
        current = self._cell_plain(row, col)
        self._set_cell_value(row, col, value)
        self._undo_stack.append((coordinate, current))

    def _push_undo(self, coordinate: Coordinate, previous: str) -> None:
        current = self._cell_plain(coordinate.row, coordinate.column)
        if current != previous:
            self._undo_stack.append((coordinate, previous))
            self._redo_stack.clear()
