"""Keyboard shared by every text view: the text editor and the CSV raw view.

``KeyboardTextArea`` holds the bindings and actions that do not depend on a language
or a document: word movement / selection / deletion, page selection, system clipboard,
duplicate, close tab and Escape. Language assistants and auto-pairs live in
``EditorTextArea``.
"""

from __future__ import annotations

import pyperclip

# noinspection PyUnresolvedReferences
from pyperclip import PyperclipException  # type: ignore[attr-defined]
from textual import events
from textual.binding import Binding
from textual.widgets import TextArea
from textual.widgets.text_area import Selection

from vg_notebook.documents import CloseRequested
from vg_notebook.editing.keys import KeyEnum, option_character_keys
from vg_notebook.editing.text_utils import TextUtils

EDITOR_SHORTCUT_IDS = frozenset({"duplicate_selection_or_line", "toggle_word_wrap"})
"""Editor bindings that ``config.json`` ``keybindings`` may remap (by binding id)."""


class KeyboardTextArea(TextArea):
    """A ``TextArea`` with vg-notebook's editing keyboard."""

    BINDINGS = [
        *TextArea.BINDINGS,
        Binding(KeyEnum.CTRL_A, "select_all", show=False, priority=True),
        Binding(
            KeyEnum.CTRL_D,
            "duplicate_selection_or_line",
            show=False,
            priority=True,
            id="duplicate_selection_or_line",
        ),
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
        Binding(
            KeyEnum.ALT_Z, "toggle_word_wrap", show=False, priority=True, id="toggle_word_wrap"
        ),
    ]

    def check_consume_key(self, key: str, character: str | None = None) -> bool:
        """Leave the macOS Option characters (``π``, ``Ω``…) to the shortcuts they run.

        Textual drops an ancestor's binding for a key the focused widget consumes, and
        a ``TextArea`` consumes every printable character.
        """
        if key in option_character_keys():
            return False
        return super().check_consume_key(key, character)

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

    # ==================== Word Wrap ====================

    def action_toggle_word_wrap(self) -> None:
        """Wrap long lines visually, or stop wrapping them (the text never changes)."""
        self.soft_wrap = not self.soft_wrap
        self.app.notify("Word wrap on" if self.soft_wrap else "Word wrap off")

    # ==================== Escape ====================

    async def _on_key(self, event: events.Key) -> None:
        """Escape only clears the selection (Textual's indent mode would move the focus)."""
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            if not self.selection.is_empty:
                self.selection = Selection.cursor(self.selection.end)
            return
        await super()._on_key(event)
