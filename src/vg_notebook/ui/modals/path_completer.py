"""Directory completion for the filename prompt (openspec modal-screens-refactor, D4)."""

from __future__ import annotations

import os
from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.widgets import Input

from vg_notebook.editing.keys import KeyEnum

MAX_COMPLETIONS = 50


class PathSuggester:
    """Lists directory completions for what the user typed, relative to ``root``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def completions(self, value: str) -> list[str]:
        """Complete the last segment of ``value`` with matching subdirectories.

        Relative values are resolved from ``root``; absolute values and values
        starting with ``~`` are accepted. Each completion keeps what the user
        typed before the last ``/`` and ends with ``/``.
        """
        head, _, prefix = value.rpartition("/")
        head = f"{head}/" if head or value.startswith("/") else ""
        base = Path(head).expanduser() if head else Path()
        if not base.is_absolute():
            base = self.root / base
        try:
            entries = list(os.scandir(base))
        except OSError:
            return []
        names: list[str] = []
        for entry in entries:
            try:
                is_dir = entry.is_dir()
            except OSError:
                continue
            if is_dir and entry.name.startswith(prefix):
                names.append(entry.name)
        names.sort(key=str.lower)
        return [f"{head}{name}/" for name in names[:MAX_COMPLETIONS]]


class PathInput(Input):
    """Input whose Tab key cycles through directory completions."""

    BINDINGS = [
        *Input.BINDINGS,
        Binding(KeyEnum.TAB, "complete", "Complete", show=False, priority=True),
    ]

    def __init__(self, suggester: PathSuggester, **kwargs) -> None:
        # Set before Input.__init__: an initial value already triggers the watcher.
        self._path_suggester = suggester
        self._candidates: list[str] = []
        self._index = -1
        self._completing = False
        super().__init__(**kwargs)

    def action_complete(self) -> None:
        """Show the next completion; the first Tab computes them from the typed text."""
        if self._index == -1:
            self._candidates = self._path_suggester.completions(self.value)
        if not self._candidates:
            return
        self._index = (self._index + 1) % len(self._candidates)
        self._completing = True
        self.value = self._candidates[self._index]
        self.cursor_position = len(self.value)

    def _watch_value(self, value: str) -> None:
        super()._watch_value(value)
        if self._completing:
            self._completing = False
        else:
            # Typing restarts the cycle.
            self._index = -1
            self._candidates = []


class PathCompleterInput(Container):
    """Single-line path input with Tab directory completion."""

    DEFAULT_CSS = """
    PathCompleterInput {
        height: 3;
    }
    """

    def __init__(
        self,
        *,
        root: Path,
        value: str = "",
        placeholder: str = "",
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self._root = root
        self._initial_value = value
        self._placeholder = placeholder

    def compose(self) -> ComposeResult:
        yield PathInput(
            PathSuggester(self._root),
            value=self._initial_value,
            placeholder=self._placeholder,
        )

    @property
    def input(self) -> PathInput:
        return self.query_one(PathInput)

    @property
    def value(self) -> str:
        return self.input.value

    @value.setter
    def value(self, value: str) -> None:
        self.input.value = value

    def focus(self, scroll_visible: bool = True) -> PathInput:
        return self.input.focus(scroll_visible)
