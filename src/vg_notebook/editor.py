from __future__ import annotations

from pathlib import Path

import pyperclip

# noinspection PyUnresolvedReferences
from pyperclip import PyperclipException  # type: ignore[attr-defined]
from textual import events
from textual.binding import Binding
from textual.coordinate import Coordinate
from textual.widgets import TextArea
from textual.widgets.text_area import Selection

from vg_notebook.documents import CloseRequested, DocumentStateChanged
from vg_notebook.editing.assistants import (
    EditingAssistant,
    EnvAssistant,
    JsonAssistant,
    MarkdownAssistant,
    PairsAssistant,
)
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editing.language_detector import LanguageDetector
from vg_notebook.editing.languages import (
    ENV_HIGHLIGHT_QUERY,
    MARKDOWN_LEVEL_QUERY,
    support_for_language,
)
from vg_notebook.editing.text_utils import TextUtils
from vg_notebook.theme.theme_manager import build_text_area_theme


class EditorTextArea(TextArea):
    """Enhanced TextArea with language-specific editing assistants."""

    # Tree-sitter queries for custom highlighting
    MARKDOWN_LEVEL_QUERY = MARKDOWN_LEVEL_QUERY

    ENV_HIGHLIGHT_QUERY = ENV_HIGHLIGHT_QUERY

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

        super().__init__(
            text,
            language=None,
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

        # Languages whose grammar this instance registered from the registry
        self._registered_languages: set[str] = set()

        # Cursor move callback
        self._on_cursor_move = None

        # Name shown for files without a path (e.g. "untitled-1")
        self.untitled_name: str | None = untitled_name

        # Apply custom theme
        vg_theme = build_text_area_theme()
        self.register_theme(vg_theme)
        self.theme = "vg_notebook"

        # Assistants used by the test compatibility layer (removed in task 5.1)
        self._json_assistant = JsonAssistant(self)
        self._markdown_assistant = MarkdownAssistant(self)
        self._env_assistant = EnvAssistant(self)

        self._assistants: list[EditingAssistant] = []
        self._pairs_assistant = PairsAssistant(self)
        self._apply_language(language)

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
        """Run the current language's assistants, then auto-pairs, then the default."""
        if self.read_only:
            await super()._on_key(event)
            return
        for assistant in self._assistants:
            if await assistant.handle_key(event):
                return
        if await self._pairs_assistant.handle_key(event):
            return
        await super()._on_key(event)

    # ==================== Language Detection & Setup ====================

    def set_language_for_path(self, file_path: Path) -> None:
        """Update language based on new file path (after save)."""
        cursor_pos = self.cursor_location
        language = LanguageDetector.detect_language(file_path)
        if self.language != language:
            self._apply_language(language)
        self.cursor_location = cursor_pos

    def _apply_language(self, name: str | None) -> None:
        """Switch to ``name`` using the language registry (grammar, assistants, pairs)."""
        support = support_for_language(name)
        if support.grammar is not None and support.name not in self._registered_languages:
            query = support.highlight_query or ""
            self.register_language(support.name, support.grammar(), query)
            self.update_highlight_query(support.name, query)
            self._registered_languages.add(support.name)
        self.language = support.name or None
        self._assistants = [assistant(self) for assistant in support.assistants]
        self._pairs_assistant = PairsAssistant(self, support.pairs)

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
