from __future__ import annotations

from pathlib import Path

import pyperclip

# noinspection PyUnresolvedReferences
from pyperclip import PyperclipException  # type: ignore[attr-defined]
from textual import events
from textual.binding import Binding
from textual.coordinate import Coordinate
from textual.widgets import TextArea

# noinspection PyProtectedMember
# TODO(language-registry): private Textual API, pinned by textual<9
from textual.widgets._text_area import get_language  # noqa: PLC2701  # pyright: ignore[reportPrivateImportUsage]
from textual.widgets.text_area import Selection

from vg_notebook.documents import CloseRequested, DocumentStateChanged
from vg_notebook.editing.assistants import (
    EnvAssistant,
    JsonAssistant,
    MarkdownAssistant,
    PairsAssistant,
)
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.language_detector import LanguageDetector
from vg_notebook.editing.text_utils import TextUtils
from vg_notebook.theme.theme_manager import build_text_area_theme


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
        Binding(KeyEnum.CTRL_A, "select_all", show=False, priority=True),
        Binding(KeyEnum.CTRL_D, "duplicate_selection_or_line", show=False, priority=True),
        Binding(KeyEnum.SUPER_A, "select_all", show=False, priority=True),
        Binding(KeyEnum.SUPER_C, "copy", show=False, priority=True),
        Binding(KeyEnum.SUPER_X, "cut", show=False, priority=True),
        Binding(KeyEnum.SUPER_V, "paste", show=False, priority=True),
        Binding(KeyEnum.CTRL_W, "request_close_tab", show=False, priority=True),
        Binding(KeyEnum.CTRL_BACKSPACE, "delete_word_left", show=False, priority=True),
        Binding(KeyEnum.CTRL_DELETE, "delete_word_right", show=False, priority=True),
        Binding(KeyEnum.ALT_BACKSPACE, "delete_word_left", show=False, priority=True),
        Binding(KeyEnum.ALT_DELETE, "delete_word_right", show=False, priority=True),
        Binding(KeyEnum.SHIFT_LEFT, "cursor_left(True)", show=False, priority=True),
        Binding(KeyEnum.SHIFT_RIGHT, "cursor_right(True)", show=False, priority=True),
        Binding(KeyEnum.SHIFT_UP, "cursor_up(True)", show=False, priority=True),
        Binding(KeyEnum.SHIFT_DOWN, "cursor_down(True)", show=False, priority=True),
        Binding(KeyEnum.CTRL_LEFT, "cursor_word_left", show=False, priority=True),
        Binding(KeyEnum.CTRL_RIGHT, "cursor_word_right", show=False, priority=True),
        Binding(KeyEnum.CTRL_SHIFT_LEFT, "cursor_word_left(True)", show=False, priority=True),
        Binding(KeyEnum.CTRL_SHIFT_RIGHT, "cursor_word_right(True)", show=False, priority=True),
        Binding(KeyEnum.ALT_LEFT, "cursor_word_left", show=False, priority=True),
        Binding(KeyEnum.ALT_RIGHT, "cursor_word_right", show=False, priority=True),
        Binding(KeyEnum.ALT_SHIFT_LEFT, "cursor_word_left(True)", show=False, priority=True),
        Binding(KeyEnum.ALT_SHIFT_RIGHT, "cursor_word_right(True)", show=False, priority=True),
    ]

    def __init__(
        self,
        text: str = "",
        *,
        file_path: Path | None = None,
        language: str | None = None,
        untitled_name: str | None = None,
        _id: str | None = None,
        classes: str | None = None,
    ):
        # Detect language from file path if not explicitly provided
        if language is None and file_path is not None:
            language = LanguageDetector.detect_language(file_path)

        # ENV mode uses bash parser with custom query
        env_mode = language == "env"
        init_language = "bash" if env_mode else language

        super().__init__(
            text,
            language=init_language,
            id=_id,
            classes=classes,
            show_line_numbers=True,
        )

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

        # Name shown for files without a path (e.g. "untitled-1")
        self.untitled_name: str | None = untitled_name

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
            self.post_message(DocumentStateChanged(self))

    def mark_saved(self) -> None:
        """Mark current text as saved (resets dirty state)."""
        self._initial_text = self.text
        self._dirty = False
        self.post_message(DocumentStateChanged(self))

    # ==================== EditableDocument ====================

    @property
    def display_name(self) -> str:
        if self.file_path is not None:
            return self.file_path.name
        return self.untitled_name or "untitled"

    @property
    def is_read_only(self) -> bool:
        return bool(self.read_only)

    @property
    def write_newline(self) -> str | None:
        return None

    def text_to_save(self) -> str:
        return self.text

    def saved_as(self, path: Path) -> None:
        """Adopt ``path`` after saving: language follows the extension, cursor stays."""
        cursor_pos = self.cursor_location
        self.file_path = path
        self.set_language_for_path(path)
        self.mark_saved()
        self.cursor_location = cursor_pos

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
        self.post_message(CloseRequested())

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
            self.selection = Selection(ordered_end, dup_end)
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

        handled, new_start, new_end = await self._json_assistant.handle_wrap_selection(
            event,
            typed_char,
            ordered_start,
            ordered_end,
            selected_text,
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
        # Preserve cursor position during language update
        cursor_pos = self.cursor_location

        language = LanguageDetector.detect_language(file_path)
        if language == "markdown":
            self._ensure_markdown_query_registered()
        elif language == "env":
            self._ensure_env_query_registered()

        if self.language != language:
            self.language = language

        # Restore cursor position
        self.cursor_location = cursor_pos

    def _ensure_markdown_query_registered(self) -> None:
        """Register custom Markdown highlighting query."""
        if self._markdown_query_registered:
            return
        self.register_language(
            "markdown",
            # TODO(language-registry): private Textual API, pinned by textual<9
            get_language("markdown"),  # pyright: ignore[reportArgumentType]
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
            # TODO(language-registry): private Textual API, pinned by textual<9
            get_language("bash"),  # pyright: ignore[reportArgumentType]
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
        self.selection = Selection(new_start, new_end)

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
        return self._json_assistant.should_insert_key_pair_with_colon(line, col, quote_char)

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
