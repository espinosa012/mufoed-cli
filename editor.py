from __future__ import annotations

import re
from pathlib import Path
import pyperclip
from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.coordinate import Coordinate
from textual.widgets import DataTable, TextArea
from textual.widgets._text_area import get_language

from theme_manager import build_text_area_theme, load_csv_theme


class EditorTextArea(TextArea):
    AUTO_CLOSE_PAIRS = {
        "(": ")",
        "[": "]",
        "{": "}",
        '"': '"',
        "'": "'",
    }

    KEY_TO_CHAR_FALLBACK = {
        "quotation_mark": '"',
        "apostrophe": "'",
        "left_parenthesis": "(",
        "left_square_bracket": "[",
        "left_curly_bracket": "{",
        "grave_accent": "`",
        "dead_grave": "`",
        "dead_grave_accent": "`",
    }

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
        id: str | None = None,
        classes: str | None = None,
    ):
        if language is None and file_path is not None:
            language = self._detect_language_for_path(file_path)
        env_mode = language == "env"
        init_language = "bash" if env_mode else language

        super().__init__(text, language=init_language, id=id, classes=classes)
        self.cursor_blink = False
        self.tab_behavior = "indent"
        self.indent_type = "spaces"
        self.file_path = file_path
        self._dirty = False
        self._initial_text = text
        self._markdown_query_registered = False
        self._env_query_registered = False

        vg_theme = build_text_area_theme()
        self.register_theme(vg_theme)
        self.theme = "vg_notebook"

        if self.language == "markdown":
            self._ensure_markdown_query_registered()
        if env_mode:
            self._ensure_env_query_registered()
            self.language = "env"

    def _on_mount(self) -> None:
        self._initial_text = self.text

    @property
    def dirty(self) -> bool:
        return self._dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        self._dirty = value

    def _on_text_area_changed(self, event: TextArea.Changed) -> None:
        new_dirty = self.text != self._initial_text
        if new_dirty != self._dirty:
            self._dirty = new_dirty
            app = self.app
            if hasattr(app, "update_tab_label"):
                app.update_tab_label(self)

    def mark_saved(self) -> None:
        self._initial_text = self.text
        self._dirty = False
        app = self.app
        if hasattr(app, "update_tab_label"):
            app.update_tab_label(self)

    def action_copy(self) -> None:
        try:
            selected = self.selected_text
            if selected:
                pyperclip.copy(selected)
        except Exception:
            pass

    def action_cut(self) -> None:
        try:
            selected = self.selected_text
            if selected:
                pyperclip.copy(selected)
        except Exception:
            pass
        super().action_cut()

    def action_paste(self) -> None:
        try:
            text = pyperclip.paste()
            if text:
                start, end = self.selection
                self.replace(text, start, end)
                return
        except Exception:
            pass
        super().action_paste()

    def action_request_close_tab(self) -> None:
        if hasattr(self.app, "action_close_tab"):
            self.app.action_close_tab()

    def action_duplicate_selection_or_line(self) -> None:
        start, end = self.selection
        ordered_start, ordered_end = self._ordered_locations(start, end)

        if ordered_start != ordered_end:
            selected_text = self.selected_text
            self.replace(
                selected_text,
                ordered_end,
                ordered_end,
                maintain_selection_offset=False,
            )
            dup_end = self._advance_location(ordered_end, selected_text)
            self.selection = (ordered_end, dup_end)
            return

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

    async def _on_key(self, event: events.Key) -> None:
        if self.read_only:
            await super()._on_key(event)
            return

        if event.key == "backspace":
            start, end = self.selection
            if start == end:
                row, col = self.cursor_location
                line = self.document.get_line(row)
                if self._should_delete_empty_pair_on_backspace(line, col):
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        "",
                        (row, col - 1),
                        (row, col + 1),
                        maintain_selection_offset=False,
                    )
                    self.cursor_location = (row, col - 1)
                    return

        typed_char = self._typed_char_from_event(event)

        if self.language == "env" and typed_char == " ":
            start, end = self.selection
            if start == end:
                row, col = self.cursor_location
                line = self.document.get_line(row)
                if self._should_insert_env_equals_on_space(line, col):
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        "=",
                        (row, col),
                        (row, col),
                        maintain_selection_offset=False,
                    )
                    return

        if self.language == "markdown" and typed_char == "`":
            start, end = self.selection
            if start == end:
                row, col = self.cursor_location
                line = self.document.get_line(row)
                if self._should_expand_markdown_fence(line, col):
                    event.stop()
                    event.prevent_default()
                    indent = self._line_indent(line)
                    self._insert_markdown_fence_block(row, col, indent)
                    return
                if event.character is None:
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        "`",
                        start,
                        end,
                        maintain_selection_offset=False,
                    )
                    return

        if typed_char in self.AUTO_CLOSE_PAIRS:
            start, end = self.selection
            if start != end:
                ordered_start, ordered_end = self._ordered_locations(start, end)
                selected_text = self.get_text_range(ordered_start, ordered_end)

                should_insert_json_colon_after_wrap = False
                if self.language == "json" and typed_char in {'"', "'"} and ordered_start[0] == ordered_end[0]:
                    row = ordered_start[0]
                    line = self.document.get_line(row)
                    should_insert_json_colon_after_wrap = self._should_insert_colon_after_wrapped_json_selection(
                        line,
                        ordered_start[1],
                        ordered_end[1],
                        typed_char,
                    )

                event.stop()
                event.prevent_default()
                self._wrap_selection_with_pair(
                    ordered_start,
                    ordered_end,
                    typed_char,
                    self.AUTO_CLOSE_PAIRS[typed_char],
                    selected_text=selected_text,
                )

                if should_insert_json_colon_after_wrap:
                    row = ordered_start[0]
                    after_closing_col = ordered_start[1] + len(selected_text) + 2
                    self._insert_json_colon_after_key(row, after_closing_col)
                    new_start = (row, ordered_start[1] + 1)
                    new_end = (row, ordered_start[1] + 1 + len(selected_text))
                    self.selection = (new_start, new_end)
                return

        if self.language == "json" and typed_char in {"{", "["}:
            start, end = self.selection
            if start == end:
                row, col = self.cursor_location
                line = self.document.get_line(row)
                event.stop()
                event.prevent_default()
                base_indent, inner_indent = self._json_block_indentation(line)
                closing_char = "}" if typed_char == "{" else "]"
                self.replace(
                    typed_char + "\n" + inner_indent + "\n" + base_indent + closing_char,
                    start,
                    end,
                    maintain_selection_offset=False,
                )
                self.cursor_location = (row + 1, len(inner_indent))
                return

        if self.language == "json" and typed_char in {'"', "'"}:
            start, end = self.selection
            if start == end:
                row, col = self.cursor_location
                line = self.document.get_line(row)
                if self._should_insert_json_key_pair_with_colon(line, col, typed_char):
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        typed_char + typed_char + ": ",
                        (row, col),
                        (row, col),
                        maintain_selection_offset=False,
                    )
                    self.cursor_location = (row, col + 1)
                    return
                if col < len(line) and line[col] == typed_char:
                    event.stop()
                    event.prevent_default()
                    should_insert_colon = self._is_json_key_closing_quote(line, col, typed_char)
                    self.action_cursor_right()
                    if should_insert_colon:
                        current_row, current_col = self.cursor_location
                        self._insert_json_colon_after_key(current_row, current_col)
                    return
                if self._should_insert_colon_on_manual_json_closing_quote(line, col, typed_char):
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        typed_char + ": ",
                        (row, col),
                        (row, col),
                        maintain_selection_offset=False,
                    )
                    return

        if typed_char in self.AUTO_CLOSE_PAIRS:
            start, end = self.selection
            if start == end:
                event.stop()
                event.prevent_default()
                closing = self.AUTO_CLOSE_PAIRS[typed_char]
                self.replace(
                    typed_char + closing,
                    start,
                    end,
                    maintain_selection_offset=False,
                )
                self.action_cursor_left()
                return

        if event.key == "enter":
            start, end = self.selection
            if start == end:
                row, _ = self.cursor_location
                line = self.document.get_line(row)

                if self.language == "json":
                    row, col = self.cursor_location
                    if self._should_insert_json_comma_on_enter(line, col):
                        event.stop()
                        event.prevent_default()
                        indent_match = re.match(r"^\s*", line)
                        indent = indent_match.group(0) if indent_match else ""
                        self.replace(
                            ",\n" + indent,
                            start,
                            end,
                            maintain_selection_offset=False,
                        )
                        return

                if self.language == "env":
                    row, col = self.cursor_location
                    if self._should_insert_env_equals_on_enter(line, col):
                        event.stop()
                        event.prevent_default()
                        indent = self._line_indent(line)
                        self.replace(
                            "=\n" + indent,
                            start,
                            end,
                            maintain_selection_offset=False,
                        )
                        return

                if self._is_empty_list_item_line(line):
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        "",
                        (row, 0),
                        (row, len(line)),
                        maintain_selection_offset=False,
                    )
                    self.cursor_location = (row, 0)
                    return

                continuation = self._list_continuation_for_line(line)
                if continuation is not None:
                    event.stop()
                    event.prevent_default()
                    self.replace(
                        "\n" + continuation,
                        start,
                        end,
                        maintain_selection_offset=False,
                    )
                    return
        await super()._on_key(event)

    def _list_continuation_for_line(self, line: str) -> str | None:
        unordered = re.match(r"^(\s*)([-*+])\s+", line)
        if unordered:
            indent, marker = unordered.groups()
            return f"{indent}{marker} "

        ordered = re.match(r"^(\s*)(\d+)([.)])\s+", line)
        if ordered:
            indent, number_text, separator = ordered.groups()
            return f"{indent}{int(number_text) + 1}{separator} "

        return None

    def _is_empty_list_item_line(self, line: str) -> bool:
        if re.match(r"^\s*[-*+]\s*$", line):
            return True
        if re.match(r"^\s*\d+[.)]\s*$", line):
            return True
        return False

    def _typed_char_from_event(self, event: events.Key) -> str | None:
        if event.character is not None:
            if event.character == "\u0300":
                return "`"
            return event.character
        if len(event.key) == 1:
            return event.key
        mapped = self.KEY_TO_CHAR_FALLBACK.get(event.key)
        if mapped is not None:
            return mapped
        lowered = event.key.lower()
        if "grave" in lowered:
            return "`"
        return None

    def _line_indent(self, line: str) -> str:
        match = re.match(r"^\s*", line)
        if match is None:
            return ""
        return match.group(0)

    def _should_expand_markdown_fence(self, line: str, col: int) -> bool:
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

    def _insert_markdown_fence_block(self, row: int, col: int, indent: str) -> None:
        self.replace(
            "`\n" + indent + "\n" + indent + "```",
            (row, col),
            (row, col),
            maintain_selection_offset=False,
        )
        self.cursor_location = (row + 1, len(indent))

    def _wrap_selection_with_pair(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        opening: str,
        closing: str,
        selected_text: str | None = None,
    ) -> None:
        ordered_start, ordered_end = self._ordered_locations(start, end)
        if selected_text is None:
            selected_text = self.get_text_range(ordered_start, ordered_end)
        self.replace(
            opening + selected_text + closing,
            ordered_start,
            ordered_end,
            maintain_selection_offset=False,
        )
        new_start = self._advance_location(ordered_start, opening)
        new_end = self._advance_location(new_start, selected_text)
        self.selection = (new_start, new_end)

    def _advance_location(self, start: tuple[int, int], text: str) -> tuple[int, int]:
        row, col = start
        if not text:
            return (row, col)
        parts = text.split("\n")
        if len(parts) == 1:
            return (row, col + len(parts[0]))
        return (row + len(parts) - 1, len(parts[-1]))

    def _ordered_locations(
        self,
        loc_a: tuple[int, int],
        loc_b: tuple[int, int],
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        if loc_a <= loc_b:
            return loc_a, loc_b
        return loc_b, loc_a

    def _json_block_indentation(self, line: str) -> tuple[str, str]:
        base_indent = self._line_indent(line)
        inner_indent = base_indent + " " * 4
        return base_indent, inner_indent

    def _should_delete_empty_pair_on_backspace(self, line: str, col: int) -> bool:
        if col <= 0 or col >= len(line):
            return False
        opening = line[col - 1]
        closing = line[col]
        expected_closing = self.AUTO_CLOSE_PAIRS.get(opening)
        return expected_closing == closing

    def _is_json_key_closing_quote(self, line: str, col: int, quote_char: str) -> bool:
        if col < 0 or col >= len(line) or line[col] != quote_char:
            return False

        opening = line.rfind(quote_char, 0, col)
        if opening < 0:
            return False

        before_opening = line[:opening]
        if not self._json_prefix_allows_key(before_opening):
            return False

        between = line[opening + 1 : col]
        if quote_char in between:
            return False

        after_closing = line[col + 1 :]
        if ":" in after_closing:
            return False

        return True

    def _insert_json_colon_after_key(self, row: int, col: int) -> None:
        line = self.document.get_line(row)
        if col > len(line):
            return

        rest = line[col:]
        if re.match(r"^\s*:", rest):
            return

        self.replace(
            ": ",
            (row, col),
            (row, col),
            maintain_selection_offset=False,
        )

    def _should_insert_colon_on_manual_json_closing_quote(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        opening = line.rfind(quote_char, 0, col)
        if opening < 0:
            return False

        before_opening = line[:opening]
        if not self._json_prefix_allows_key(before_opening):
            return False

        between = line[opening + 1 : col]
        if quote_char in between:
            return False

        after_cursor = line[col:]
        if ":" in after_cursor:
            return False

        return True

    def _should_insert_json_key_pair_with_colon(
        self,
        line: str,
        col: int,
        quote_char: str,
    ) -> bool:
        before_cursor = line[:col]
        if not self._json_prefix_allows_key(before_cursor):
            return False

        after_cursor = line[col:]
        if ":" in after_cursor:
            return False

        if col < len(line) and line[col] == quote_char:
            return False

        return True

    def _json_prefix_allows_key(self, prefix: str) -> bool:
        stripped = prefix.strip()
        if stripped == "":
            return True
        if stripped.endswith(","):
            return True
        if stripped.endswith("{"):
            return True
        return False

    def _should_insert_json_comma_on_enter(self, line: str, col: int) -> bool:
        effective_line = line.rstrip()
        if col not in {len(line), len(effective_line)}:
            return False

        stripped = effective_line.strip()
        if not stripped:
            return False

        if stripped.endswith((",", "{", "[", "}", "]")):
            return False

        return True

    def _should_insert_env_equals_on_enter(self, line: str, col: int) -> bool:
        effective_line = line.rstrip()
        if col not in {len(line), len(effective_line)}:
            return False

        stripped = effective_line.strip()
        if not stripped or stripped.startswith("#"):
            return False

        if "=" in stripped:
            return False

        return (
            re.match(r"^(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*$", stripped)
            is not None
        )

    def _should_insert_env_equals_on_space(self, line: str, col: int) -> bool:
        effective_line = line.rstrip()
        if col != len(effective_line):
            return False

        stripped = effective_line.strip()
        if not stripped or stripped.startswith("#"):
            return False

        if "=" in stripped:
            return False

        return (
            re.match(r"^(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*$", stripped)
            is not None
        )

    def _should_insert_colon_after_wrapped_json_selection(
        self,
        line: str,
        start_col: int,
        end_col: int,
        quote_char: str,
    ) -> bool:
        before = line[:start_col]
        if not self._json_prefix_allows_key(before):
            return False

        selected = line[start_col:end_col]
        if not selected.strip():
            return False
        if quote_char in selected:
            return False

        after = line[end_col:]
        if ":" in after:
            return False

        return True

    @staticmethod
    def _detect_language_for_path(file_path: Path) -> str | None:
        if EditorTextArea._is_env_filename(file_path.name):
            return "env"
        suffix = file_path.suffix.lower()
        if suffix == ".md":
            return "markdown"
        if suffix == ".py":
            return "python"
        if suffix == ".json":
            return "json"
        if suffix == ".toml":
            return "toml"
        if suffix == ".yaml" or suffix == ".yml":
            return "yaml"
        if suffix == ".html":
            return "html"
        if suffix == ".css":
            return "css"
        if suffix == ".js":
            return "javascript"
        if suffix == ".ts":
            return "typescript"
        if suffix == ".sh":
            return "bash"
        if suffix == ".sql":
            return "sql"
        return None

    def set_language_for_path(self, file_path: Path) -> None:
        language = self._detect_language_for_path(file_path)
        if language == "markdown":
            self._ensure_markdown_query_registered()
        if language == "env":
            self._ensure_env_query_registered()
        self.language = language

    @staticmethod
    def _is_env_filename(name: str) -> bool:
        return name == ".env" or name.startswith(".env.") or name.endswith(".env")

    def _ensure_markdown_query_registered(self) -> None:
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
        if self._env_query_registered:
            return
        self.register_language(
            "env",
            get_language("bash"),
            self.ENV_HIGHLIGHT_QUERY,
        )
        self.update_highlight_query("env", self.ENV_HIGHLIGHT_QUERY)
        self._env_query_registered = True


class CsvViewer(DataTable):
    BINDINGS = [
        Binding("tab", "tab_next_cell", show=False, priority=True),
        Binding("shift+tab", "tab_prev_cell", show=False, priority=True),
        Binding("ctrl+a", "select_all", show=False, priority=True),
        Binding("super+a", "select_all", show=False, priority=True),
        Binding("super+c", "copy", show=False, priority=True),
        Binding("super+x", "cut", show=False, priority=True),
        Binding("super+v", "paste", show=False, priority=True),
    ]

    def __init__(
        self,
        rows: list[list[str]],
        *,
        file_path: Path | None = None,
        delimiter: str = ",",
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(show_header=True, show_row_labels=True, id=id, classes=classes)
        self.file_path = file_path
        self.delimiter = delimiter
        self._dirty = False
        self._initial_rows: list[list[str]] = []
        self._csv_theme = load_csv_theme()
        self._column_colors = self._csv_theme["column_colors"]
        self._header_active_style = self._csv_theme["header_active"]
        self._header_cache: list[str] = []
        self._active_column: int | None = None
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
            self.add_column(self._header_label_text(index, active=False))
        self._initial_rows = []
        for row_index, row in enumerate(rows[1:], start=1):
            row_values = list(row)
            if len(row_values) < max_cols:
                row_values += [""] * (max_cols - len(row_values))
            self._initial_rows.append(list(row_values))
            label = str(row_index)
            styled_row = [
                self._styled_cell(value, col_index)
                for col_index, value in enumerate(row_values)
            ]
            self.add_row(*styled_row, label=label)
        self.cursor_coordinate = Coordinate(0 if self.total_rows else 0, 0)

    def _header_label_text(self, column_index: int, *, active: bool) -> Text:
        label = self._header_cache[column_index] if column_index < len(self._header_cache) else ""
        color = self._column_color(column_index)
        text = Text(str(label), style=color)
        if active:
            text.stylize(self._header_active_style)
        return text

    def _styled_cell(self, value: str, column_index: int) -> Text:
        color = self._column_color(column_index)
        if color:
            return Text(str(value), style=color)
        return Text(str(value))

    def _column_color(self, column_index: int) -> str:
        if not self._column_colors:
            return ""
        return self._column_colors[column_index % len(self._column_colors)]

    def _row_values_at(self, row_index: int) -> list[str]:
        row_key = self._row_locations.get_key(row_index)
        values: list[str] = []
        for column in self.ordered_columns:
            cell = self.get_cell(row_key, column.key)
            if isinstance(cell, Text):
                values.append(cell.plain)
            else:
                values.append(str(cell))
        return values

    def _update_dirty_state(self) -> None:
        if self.total_rows == 0:
            self._dirty = False
            return
        for index in range(len(self.rows)):
            current = self._row_values_at(index)
            original_index = index
            if original_index >= len(self._initial_rows) or current != self._initial_rows[original_index]:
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

    def _update_header_highlight(self, column_index: int) -> None:
        if not self._header_cache:
            return
        if self._active_column == column_index:
            return
        previous = self._active_column
        self._active_column = column_index
        if previous is not None and 0 <= previous < len(self.ordered_columns):
            self.ordered_columns[previous].label = self._header_label_text(previous, active=False)
            self.refresh_column(previous)
        if 0 <= column_index < len(self.ordered_columns):
            self.ordered_columns[column_index].label = self._header_label_text(column_index, active=True)
            self.refresh_column(column_index)
        self._cell_render_cache.clear()
        self._update_count += 1
        self.refresh()

    def _notify_status(self) -> None:
        app = self.app
        if hasattr(app, "update_csv_status"):
            app.update_csv_status(self)

    def on_mount(self) -> None:
        self._update_header_highlight(self.cursor_column)
        self._notify_status()

    def on_data_table_cell_highlighted(self, event: DataTable.CellHighlighted) -> None:
        if self._editing_cell is not None and event.coordinate != self._editing_cell:
            self._commit_edit()
        self._update_header_highlight(event.coordinate.column)
        self._notify_status()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        self._notify_status()

    def watch_cursor_coordinate(self, old: Coordinate, new: Coordinate) -> None:
        super().watch_cursor_coordinate(old, new)
        if old.column != new.column:
            self._update_header_highlight(new.column)
        self._notify_status()

    def action_tab_next_cell(self) -> None:
        if self.total_rows == 0:
            return
        self._commit_edit()
        row, col = self.cursor_coordinate
        next_col = col + 1
        if next_col >= len(self.ordered_columns):
            next_col = 0
        self.cursor_coordinate = Coordinate(row, next_col)
        self._update_header_highlight(self.cursor_column)

    def action_tab_prev_cell(self) -> None:
        if self.total_rows == 0:
            return
        self._commit_edit()
        row, col = self.cursor_coordinate
        prev_col = col - 1
        if prev_col < 0:
            prev_col = len(self.ordered_columns) - 1
        self.cursor_coordinate = Coordinate(row, prev_col)
        self._update_header_highlight(self.cursor_column)

    def action_cursor_left(self) -> None:
        self._commit_edit()
        super().action_cursor_left()
        self._update_header_highlight(self.cursor_column)

    def action_cursor_right(self) -> None:
        self._commit_edit()
        super().action_cursor_right()
        self._update_header_highlight(self.cursor_column)

    def action_cursor_up(self) -> None:
        self._commit_edit()
        super().action_cursor_up()
        self._update_header_highlight(self.cursor_column)

    def action_cursor_down(self) -> None:
        self._commit_edit()
        super().action_cursor_down()
        self._update_header_highlight(self.cursor_column)

    def action_select_all(self) -> None:
        if self.total_rows == 0:
            return
        self.cursor_coordinate = Coordinate(0, 0)
        self._notify_status()

    def action_select_cursor(self) -> None:
        self._start_edit()

    def action_copy(self) -> None:
        try:
            row, col = self.cursor_coordinate
            if row < 0:
                return
            row_key = self._row_locations.get_key(row)
            column_key = self._column_locations.get_key(col)
            cell = self.get_cell(row_key, column_key)
            if isinstance(cell, Text):
                value = cell.plain
            else:
                value = str(cell)
            if value:
                pyperclip.copy(value)
        except Exception:
            pass

    def action_cut(self) -> None:
        try:
            self.action_copy()
        finally:
            row, col = self.cursor_coordinate
            if row < 0:
                return
            row_key = self._row_locations.get_key(row)
            column_key = self._column_locations.get_key(col)
            previous = self._cell_plain(row, col)
            self.update_cell(row_key, column_key, self._styled_cell("", col), update_width=True)
            self._push_undo(Coordinate(row, col), previous)
            self._update_dirty_state()

    def action_paste(self) -> None:
        try:
            content = pyperclip.paste()
        except Exception:
            return
        if not content:
            return
        self._paste_block(content)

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
            if row < 0:
                return
            row_key = self._row_locations.get_key(row)
            column_key = self._column_locations.get_key(col)
            previous = self._cell_plain(row, col)
            self.update_cell(row_key, column_key, self._styled_cell("", col), update_width=True)
            self._push_undo(Coordinate(row, col), previous)
            self._update_dirty_state()
            return

        if event.key == "backspace":
            event.stop()
            event.prevent_default()
            self._start_edit(initial="")
            self._commit_edit()
            return
        if event.character is not None and len(event.character) == 1:
            event.stop()
            event.prevent_default()
            self._start_edit(initial=event.character)
            return

    def _paste_block(self, content: str) -> None:
        rows = [line.split("\t") for line in content.splitlines()]
        if not rows:
            return
        start_row, start_col = self.cursor_coordinate
        if start_row < 0:
            start_row = 0
        max_rows = self.total_rows
        max_cols = len(self.ordered_columns)
        for r_offset, row in enumerate(rows):
            row_index = start_row + r_offset
            if row_index >= max_rows:
                break
            row_key = self._row_locations.get_key(row_index)
            for c_offset, value in enumerate(row):
                col_index = start_col + c_offset
                if col_index >= max_cols:
                    break
                column_key = self._column_locations.get_key(col_index)
                previous = self._cell_plain(row_index, col_index)
                self.update_cell(
                    row_key,
                    column_key,
                    self._styled_cell(value, col_index),
                    update_width=True,
                )
                self._push_undo(Coordinate(row_index, col_index), previous)
        self._update_dirty_state()

    def _start_edit(self, initial: str | None = None) -> None:
        row, col = self.cursor_coordinate
        if row < 0:
            return
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        cell = self.get_cell(row_key, column_key)
        if isinstance(cell, Text):
            original = cell.plain
        else:
            original = str(cell)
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
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(self._edit_buffer, col),
            update_width=True,
        )
        self._update_dirty_state()

    def _commit_edit(self) -> None:
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        previous = self._edit_original
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(self._edit_buffer, col),
            update_width=True,
        )
        self._editing_cell = None
        self._push_undo(Coordinate(row, col), previous)
        self._update_dirty_state()

    def _cancel_edit(self) -> None:
        if self._editing_cell is None:
            return
        row, col = self._editing_cell
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(self._edit_original, col),
            update_width=True,
        )
        self._editing_cell = None
        self._update_dirty_state()

    def action_undo(self) -> None:
        if not self._undo_stack:
            return
        coordinate, previous = self._undo_stack.pop()
        row, col = coordinate
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        current = self._cell_plain(row, col)
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(previous, col),
            update_width=True,
        )
        self._redo_stack.append((coordinate, current))
        self._update_dirty_state()

    def action_redo(self) -> None:
        if not self._redo_stack:
            return
        coordinate, value = self._redo_stack.pop()
        row, col = coordinate
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        current = self._cell_plain(row, col)
        self.update_cell(
            row_key,
            column_key,
            self._styled_cell(value, col),
            update_width=True,
        )
        self._undo_stack.append((coordinate, current))
        self._update_dirty_state()

    def _push_undo(self, coordinate: Coordinate, previous: str) -> None:
        current = self._cell_plain(coordinate.row, coordinate.column)
        if current == previous:
            return
        self._undo_stack.append((coordinate, previous))
        self._redo_stack.clear()

    def _cell_plain(self, row: int, col: int) -> str:
        row_key = self._row_locations.get_key(row)
        column_key = self._column_locations.get_key(col)
        cell = self.get_cell(row_key, column_key)
        if isinstance(cell, Text):
            return cell.plain
        return str(cell)
