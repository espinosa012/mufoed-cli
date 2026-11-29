from __future__ import annotations

from pathlib import Path

import pyperclip

# noinspection PyUnresolvedReferences
from pyperclip import PyperclipException  # type: ignore[attr-defined]
from textual import events
from textual.binding import Binding
from textual.widgets import TextArea
from textual.widgets.text_area import Selection

from vg_notebook.documents import CloseRequested, DocumentStateChanged
from vg_notebook.editing.assistants import (
    EditingAssistant,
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
from vg_notebook.theme import build_text_area_theme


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
        Binding(KeyEnum.SHIFT_PAGE_UP, "cursor_page_up(True)", show=False, priority=True),
        Binding(KeyEnum.SHIFT_PAGE_DOWN, "cursor_page_down(True)", show=False, priority=True),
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

        # Name shown for files without a path (e.g. "untitled-1")
        self.untitled_name: str | None = untitled_name

        self._assistants: list[EditingAssistant] = []
        self._pairs_assistant = PairsAssistant(self)
        self._apply_language(language)

    def _on_mount(self, event: events.Mount) -> None:
        """Initialize text after mount."""
        super()._on_mount(event)
        self._initial_text = self.text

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

    # ==================== Page Movement ====================

    def action_cursor_page_up(self, select: bool = False) -> None:
        """Move the cursor up one page, extending the selection if ``select``."""
        self._move_page(-1, select)

    def action_cursor_page_down(self, select: bool = False) -> None:
        """Move the cursor down one page, extending the selection if ``select``."""
        self._move_page(1, select)

    def _move_page(self, direction: int, select: bool) -> None:
        """Textual's ``cursor_page_*`` logic, with an optional selection."""
        if not self.show_cursor:
            if direction < 0:
                self.scroll_page_up()
            else:
                self.scroll_page_down()
            return
        height = self.content_size.height * direction
        _, cursor_location = self.selection
        target = self.navigator.get_location_at_y_offset(cursor_location, height)
        self.scroll_relative(y=height, animate=False)
        self.move_cursor(target, select=select)

    # ==================== Key Event Handling ====================

    async def _on_key(self, event: events.Key) -> None:
        """Run the current language's assistants, then auto-pairs, then the default."""
        if event.key == KeyEnum.ESCAPE:
            # Textual's indent mode moves the focus on Escape; here it only clears the selection.
            event.stop()
            event.prevent_default()
            if not self.selection.is_empty:
                self.selection = Selection.cursor(self.selection.end)
            return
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
        theme = build_text_area_theme(scope=support.theme_scope)
        self.register_theme(theme)
        self.theme = theme.name
        self._assistants = [assistant(self) for assistant in support.assistants]
        self._pairs_assistant = PairsAssistant(self, support.pairs)
