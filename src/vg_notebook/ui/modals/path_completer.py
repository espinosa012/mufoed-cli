"""Path completer with suggestion popup for file save dialogs."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.suggester import Suggester
from textual.widgets import Input

from vg_notebook.editing.keys import KeyEnum


class PathInput(Input):
    """Input subclass that intercepts Tab for path cycling."""

    CSS = """
    PathInput {
        height: 1;
    }
    """

    BINDINGS = [
        *Input.BINDINGS,
        Binding(KeyEnum.TAB, "cycle_path", "Cycle Path", show=False),
    ]

    def __init__(
        self,
        value: str = "./",
        placeholder: str = "",
        on_tab: Callable[[], None] | None = None,
        on_change: Callable[[str], None] | None = None,
    ) -> None:
        self._on_tab_callback = on_tab
        self._on_change_callback = on_change
        super().__init__(value=value, placeholder=placeholder)

    def action_cycle_path(self) -> None:
        if self._on_tab_callback:
            self._on_tab_callback()


class PathSuggester(Suggester):
    """Suggester that provides path completions based on filesystem."""

    def __init__(self, case_sensitive: bool = False) -> None:
        super().__init__(use_cache=False, case_sensitive=case_sensitive)

    async def get_suggestion(self, value: str) -> str | None:
        if not value or not value.strip():
            return None
        suggestions = await self.get_suggestions(value.strip())
        if suggestions:
            return suggestions[0]
        return None

    async def get_suggestions(self, value: str) -> list[str]:
        if not value or not value.strip():
            return []

        value = value.strip()
        try:
            path = Path(value)

            if path.is_absolute():
                # Absolute paths are not completed yet (see modal-screens-refactor).
                return []
            elif value.startswith("."):
                return await self._handle_relative_path(value)
            else:
                return await self._handle_relative_path(value)

        except (OSError, PermissionError, ValueError):
            return []

        return []

    async def _handle_relative_path(self, value: str) -> list[str]:
        if value.startswith("."):
            rest = value[1:].lstrip("/\\")
            if not rest:
                return self._list_directory(Path.cwd())
            if "/" in rest or "\\" in rest:
                parts = rest.split("/", 1)
                if "\\" in parts[0]:
                    parts = parts[0].split("\\", 1)
                base = Path.cwd()
                parent = base / parts[0]
                prefix = parts[1] if len(parts) > 1 else ""
            else:
                parent = Path.cwd()
                prefix = rest
        else:
            if "/" in value:
                parts = value.split("/", 1)
                base = Path(parts[0])
                if not base.is_dir():
                    return []
                parent = base
                prefix = parts[1] if len(parts) > 1 else ""
            else:
                parent = Path.cwd()
                prefix = value

        if not parent.is_dir():
            return []

        return self._list_matching(parent, prefix)

    def _list_directory(self, directory: Path) -> list[str]:
        try:
            entries = []
            for entry in os.scandir(directory):
                try:
                    if entry.is_dir():
                        entries.append(entry.name + "/")
                    else:
                        entries.append(entry.name)
                except (OSError, PermissionError):
                    continue
            entries.sort(key=lambda x: (not x.endswith("/"), x.lower()))
            return entries[:20]
        except (OSError, PermissionError):
            return []

    def _list_matching(self, parent: Path, prefix: str) -> list[str]:
        try:
            entries = []
            for entry in os.scandir(parent):
                try:
                    if not entry.name.startswith(prefix):
                        continue
                    if entry.is_dir():
                        entries.append(entry.name + "/")
                    else:
                        entries.append(entry.name)
                except (OSError, PermissionError):
                    continue
            entries.sort(key=lambda x: (not x.endswith("/"), x.lower()))
            return entries[:20]
        except (OSError, PermissionError):
            return []


class PathCompleterInput(Container):
    """Input widget with path autocomplete popup and Tab cycling."""

    CSS = """
    PathCompleterInput {
        height: 3;
    }
    PathCompleterInput > PathInput {
        height: 1;
    }
    """

    def __init__(
        self,
        value: str = "./",
        placeholder: str = "",
        on_change: Callable[[str], None] | None = None,
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self._placeholder = placeholder
        self._on_change_callback = on_change
        self._suggestions: list[str] = []
        self._tab_index = -1
        self._suggester = PathSuggester()

    def compose(self) -> ComposeResult:
        yield PathInput(
            value="./",
            placeholder=self._placeholder,
            on_tab=self._cycle_tab,
            on_change=self._on_input_changed_from_child,
        )

    @property
    def value(self) -> str:
        return self._input.value

    @value.setter
    def value(self, v: str) -> None:
        self._input.value = v

    @property
    def _input(self) -> PathInput:
        return self.query_one(PathInput)

    def focus(self, scroll_visible: bool = True) -> PathInput:
        return self._input.focus(scroll_visible)

    def _cycle_tab(self) -> None:
        """Sync wrapper for Tab cycling (calls async version)."""
        asyncio.create_task(self._cycle_tab_async())

    async def _cycle_tab_async(self) -> None:
        """Cycle through directory suggestions on Tab press."""
        current = self._input.value
        cursor_pos = self._input.cursor_position

        if cursor_pos >= len(current):
            base_path = current if current.endswith("/") else current.rstrip("/")
            suggestions = await self._suggester.get_suggestions(current)
            self._suggestions = suggestions
            self._tab_index = -1
        else:
            base_path = current.rstrip("/")

        directories = [s for s in self._suggestions if s.endswith("/")]
        if not directories:
            return

        self._tab_index = (self._tab_index + 1) % len(directories)
        suggestion = directories[self._tab_index].rstrip("/")

        if "/" in base_path and base_path != "./":
            parts = base_path.rsplit("/", 1)
            new_value = parts[0] + "/" + suggestion + "/"
        else:
            new_value = "./" + suggestion + "/"

        self._input.value = new_value
        self._input.cursor_position = len(new_value) - 1

    def _on_input_changed_from_child(self, value: str) -> None:
        """Handle changes from PathInput."""
        if self._on_change_callback:
            self._on_change_callback(value)
        self._tab_index = -1
        asyncio.create_task(self._suggester.get_suggestions(value))

    def on_mount(self) -> None:
        self._input.focus()
