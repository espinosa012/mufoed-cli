"""Find / replace bar acting on one ``TextArea`` (it knows nothing about the app)."""

from __future__ import annotations

from collections.abc import Callable

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Input, Static, TextArea
from textual.widgets.text_area import Selection

from vg_notebook.editing.keys import KeyEnum, option_character_keys
from vg_notebook.editing.search import (
    Location,
    Match,
    find_matches,
    match_at_or_after,
    match_before,
    replace_all,
)

NO_RESULTS = "No results"
READ_ONLY_WARNING = "This file is read-only"


class FindInput(Input):
    """The bar's fields: they leave the macOS Option characters to the bar's shortcuts."""

    def check_consume_key(self, key: str, character: str | None) -> bool:
        if key in option_character_keys():
            return False
        return super().check_consume_key(key, character)


class FindBar(Horizontal):
    """Search (and optionally replace) in a ``TextArea``.

    ``open(target, replace=...)`` shows it; ``Esc`` closes it and gives the focus back.
    Keys: ``Enter`` / ``F3`` next, ``Shift+Enter`` / ``Shift+F3`` previous, ``Alt+C``
    case sensitivity, ``Tab`` switches fields; in the replace field ``Enter`` replaces
    the current match and ``Alt+A`` replaces all of them. On macOS the app's keymap adds
    the characters ``Option+C`` / ``Option+A`` type (binding ids ``find_toggle_case`` /
    ``find_replace_all``).
    """

    # Priority: the focused Input would insert the macOS Option characters first.
    BINDINGS = [
        Binding(KeyEnum.ALT_C, "toggle_case", show=False, priority=True, id="find_toggle_case"),
        Binding(KeyEnum.ALT_A, "replace_all", show=False, priority=True, id="find_replace_all"),
    ]

    DEFAULT_CSS = """
    FindBar {
        height: 3;
        padding: 0 1;
        background: $surface;
    }
    FindBar.hidden {
        display: none;
    }
    FindBar Input {
        width: 1fr;
    }
    FindBar #replace-input.hidden {
        display: none;
    }
    FindBar Static {
        width: auto;
        padding: 1 1 0 1;
    }
    """

    def __init__(self, *, id: str | None = None) -> None:
        super().__init__(id=id, classes="hidden")
        self._target: TextArea | None = None
        self._anchor: Location = (0, 0)
        self._matches: list[Match] = []
        self._replace_mode = False
        self.case_sensitive = False

    def compose(self) -> ComposeResult:
        yield FindInput(placeholder="Find", id="find-input")
        yield FindInput(placeholder="Replace", id="replace-input", classes="hidden")
        yield Static("", id="find-options")
        yield Static("", id="find-count")

    # ------------------------------------------------------------------ state

    @property
    def is_open(self) -> bool:
        return not self.has_class("hidden")

    @property
    def target(self) -> TextArea | None:
        return self._target

    @property
    def matches(self) -> list[Match]:
        return list(self._matches)

    @property
    def _find_input(self) -> Input:
        return self.query_one("#find-input", Input)

    @property
    def _replace_input(self) -> Input:
        return self.query_one("#replace-input", Input)

    def open(self, target: TextArea, *, replace: bool = False) -> None:
        """Show the bar for ``target``, pre-filled with a single-line selection."""
        self._target = target
        self._replace_mode = replace
        self._anchor = target.selection.start
        selected = target.selected_text
        if selected and "\n" not in selected:
            self._anchor = min(target.selection)
            with self._find_input.prevent(Input.Changed):
                self._find_input.value = selected
        self._replace_input.set_class(not replace, "hidden")
        self.remove_class("hidden")
        (self._replace_input if replace and self._find_input.value else self._find_input).focus()
        self._search()

    def close(self) -> None:
        """Hide the bar and give the focus back to the text."""
        target = self._target
        self.add_class("hidden")
        self._target = None
        self._matches = []
        if target is not None and target.is_attached:
            target.focus()

    # ----------------------------------------------------------------- search

    def _recompute(self) -> None:
        target = self._target
        query = self._find_input.value
        self._matches = (
            find_matches(target.document.lines, query, case_sensitive=self.case_sensitive)
            if target is not None
            else []
        )

    def _current_index(self) -> int | None:
        if self._target is None:
            return None
        selection = tuple(sorted(self._target.selection))
        for index, match in enumerate(self._matches):
            if match == selection:
                return index
        return None

    def _select(self, index: int | None) -> None:
        if self._target is not None and index is not None:
            start, end = self._matches[index]
            self._target.selection = Selection(start, end)
            self._target.scroll_cursor_visible()
        self._update_count()

    def _update_count(self) -> None:
        index = self._current_index()
        if not self._matches:
            text = NO_RESULTS if self._find_input.value else ""
        elif index is None:
            text = f"{len(self._matches)} found"
        else:
            text = f"{index + 1}/{len(self._matches)}"
        self.query_one("#find-count", Static).update(text)
        self.query_one("#find-options", Static).update("Aa" if self.case_sensitive else "")

    def _search(self) -> None:
        """Select the first match at or after the anchor."""
        self._recompute()
        self._select(match_at_or_after(self._matches, self._anchor))

    def find_next(self) -> None:
        """Select the next match after the current selection (wrapping)."""
        if self._target is None:
            return
        self._recompute()
        current = self._current_index()
        if current is not None:
            index = (current + 1) % len(self._matches)
        else:
            index = match_at_or_after(self._matches, max(self._target.selection))
        self._select(index)

    def find_previous(self) -> None:
        """Select the match before the current selection (wrapping)."""
        if self._target is None:
            return
        self._recompute()
        self._select(match_before(self._matches, min(self._target.selection)))

    def action_toggle_case(self) -> None:
        self.toggle_case()

    def action_replace_all(self) -> None:
        self.replace_everything()

    def toggle_case(self) -> None:
        self.case_sensitive = not self.case_sensitive
        if self._target is not None:
            self._anchor = min(self._target.selection)
        self._search()

    # ---------------------------------------------------------------- replace

    def _can_replace(self) -> bool:
        if self._target is None:
            return False
        if self._target.read_only:
            self.app.notify(READ_ONLY_WARNING, severity="warning")
            return False
        return True

    def replace_current(self) -> None:
        """Replace the selected match, then select the next one."""
        if not self._can_replace():
            return
        target = self._target
        assert target is not None
        self._recompute()
        current = self._current_index()
        if current is None:
            self.find_next()
            return
        start, end = self._matches[current]
        result = target.replace(self._replace_input.value, start, end)
        self._recompute()
        self._select(match_at_or_after(self._matches, result.end_location))

    def replace_everything(self) -> None:
        """Replace every match in one edit (a single undo step)."""
        if not self._can_replace():
            return
        target = self._target
        assert target is not None
        text, count = replace_all(
            target.document.lines,
            self._find_input.value,
            self._replace_input.value,
            case_sensitive=self.case_sensitive,
        )
        if count == 0:
            self._update_count()
            return
        row, column = target.cursor_location
        target.replace(text, (0, 0), target.document.end)
        row = min(row, target.document.line_count - 1)
        target.cursor_location = (row, min(column, len(target.document.get_line(row))))
        self._recompute()
        self._update_count()
        self.app.notify(f"{count} replaced")

    # ------------------------------------------------------------------- keys

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        if event.input.id == "find-input":
            self._search()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if event.input.id == "replace-input":
            self.replace_current()
        else:
            self.find_next()

    def on_key(self, event: events.Key) -> None:
        key = event.key
        actions: dict[str, Callable[[], None]] = {
            KeyEnum.ESCAPE: self.close,
            KeyEnum.F3: self.find_next,
            KeyEnum.SHIFT_F3: self.find_previous,
            KeyEnum.SHIFT_ENTER: self.find_previous,
            KeyEnum.TAB: self._switch_field,
            KeyEnum.SHIFT_TAB: self._switch_field,
        }
        action = actions.get(key)
        if action is None:
            return
        event.stop()
        event.prevent_default()
        action()

    def _switch_field(self) -> None:
        """``Tab`` moves between the two fields and never leaves the bar."""
        if not self._replace_mode:
            return
        if self._find_input.has_focus:
            self._replace_input.focus()
        else:
            self._find_input.focus()
