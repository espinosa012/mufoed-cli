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
        ("open recent", "open_recent", "Open a recently used file"),
        ("new file in explorer", "explorer_new_file", "Create a file in the explorer's folder"),
        ("new folder", "explorer_new_folder", "Create a folder in the explorer's folder"),
        ("rename or move", "explorer_rename", "Rename or move the explorer's entry"),
        ("toggle word wrap", "toggle_word_wrap", "Wrap long lines, or stop wrapping them"),
        ("git diff", "git_diff", "Show the current file's changes against HEAD"),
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


def display_path(path: Path, root: Path) -> str:
    """``path`` relative to ``root`` when inside it, else with ``~`` for the home folder."""
    if path.is_relative_to(root):
        return path.relative_to(root).as_posix()
    home = Path.home()
    if path.is_relative_to(home):
        return "~/" + path.relative_to(home).as_posix()
    return path.as_posix()


class RecentFilesProvider(command.Provider):
    """Recently used files, most recent first (see ``recent_files_provider``)."""

    paths: tuple[Path, ...] = ()
    root: Path = Path(".")

    def _open(self, path: Path) -> None:
        self.app.post_message(OpenFileRequested(path))

    async def discover(self) -> command.Hits:
        for path in self.paths:
            yield command.DiscoveryHit(
                display_path(path, self.root), lambda path=path: self._open(path)
            )

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for path in self.paths:
            shown = display_path(path, self.root)
            if (score := matcher.match(shown)) > 0:
                yield command.Hit(
                    score, matcher.highlight(shown), lambda path=path: self._open(path)
                )


def recent_files_provider(paths: list[Path], root: Path) -> type[RecentFilesProvider]:
    """A provider listing ``paths`` (already filtered and ordered)."""
    return type(
        "BoundRecentFilesProvider",
        (RecentFilesProvider,),
        {"paths": tuple(paths), "root": Path(root)},
    )
