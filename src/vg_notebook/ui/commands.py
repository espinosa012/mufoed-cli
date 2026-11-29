"""Command palette providers."""

from __future__ import annotations

import asyncio
from pathlib import Path

from textual import command
from textual.message import Message

from vg_notebook.managers.file_manager import FileManager

DISCOVERY_LIMIT = 200
"""Files shown by the quick open palette before anything is typed."""


class SettingsCommandProvider(command.Provider):
    """Command provider for opening settings."""

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        name = "settings"
        if (match := matcher.match(name)) > 0:
            yield command.Hit(
                match, matcher.highlight(name), self._open_settings, help="Open settings"
            )

    def _open_settings(self) -> None:
        # Resolved by name: the provider does not need to know the app class.
        self.app.call_later(self.app.run_action, "open_settings")


class SaveAsCommandProvider(command.Provider):
    """Command provider for "save as" (works in every terminal, unlike Ctrl+Shift+S)."""

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        name = "save as"
        if (match := matcher.match(name)) > 0:
            yield command.Hit(
                match, matcher.highlight(name), self._save_as, help="Save the current tab as…"
            )

    def _save_as(self) -> None:
        self.app.call_later(self.app.run_action, "save_as")


class EditorCommandProvider(command.Provider):
    """Command provider for find, replace and go to line."""

    COMMANDS = (
        ("find", "find", "Find in the current file"),
        ("replace", "replace", "Find and replace in the current file"),
        ("go to line", "go_to_line", "Go to a line (or a CSV row)"),
        ("open file", "quick_open", "Open a file of the project by its path"),
    )

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for name, action, help_text in self.COMMANDS:
            if (match := matcher.match(name)) > 0:
                yield command.Hit(
                    match,
                    matcher.highlight(name),
                    lambda action=action: self._run(action),
                    help=help_text,
                )

    def _run(self, action: str) -> None:
        self.app.call_later(self.app.run_action, action)


class OpenFileRequested(Message):
    """Quick open chose a file; the app opens it like a file chosen in the explorer."""

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path


class FileOpenProvider(command.Provider):
    """Quick open: fuzzy search over the project files (see ``file_open_provider``)."""

    root: Path = Path(".")

    async def startup(self) -> None:
        self._files = await asyncio.to_thread(FileManager.list_project_files, self.root)

    def _relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def _open(self, path: Path) -> None:
        self.app.post_message(OpenFileRequested(path))

    async def discover(self) -> command.Hits:
        for path in self._files[:DISCOVERY_LIMIT]:
            yield command.DiscoveryHit(self._relative(path), lambda path=path: self._open(path))

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for path in self._files:
            relative = self._relative(path)
            if (score := matcher.match(relative)) > 0:
                yield command.Hit(
                    score, matcher.highlight(relative), lambda path=path: self._open(path)
                )


def file_open_provider(root: Path) -> type[FileOpenProvider]:
    """A quick open provider bound to ``root`` (Textual instantiates providers by class)."""
    return type("BoundFileOpenProvider", (FileOpenProvider,), {"root": Path(root)})
