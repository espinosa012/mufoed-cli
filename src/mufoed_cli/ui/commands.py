"""Command palette providers."""

from __future__ import annotations

import asyncio
from pathlib import Path

from textual import command
from textual.message import Message

from mufoed_cli.managers.file_manager import FileManager
from mufoed_cli.managers.git import FileVersion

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
        ("toggle view", "toggle_view", "CSV table / text, or Markdown text / rendered preview"),
        ("toggle focus", "toggle_focus", "Move the focus between the explorer and the editor"),
        ("insert row", "insert_row", "Insert an empty row below the cursor in a CSV table"),
        ("toggle word wrap", "toggle_word_wrap", "Wrap long lines, or stop wrapping them"),
        ("toggle split preview", "toggle_split_preview", "Markdown beside its live preview"),
        ("edit theme", "edit_theme", "Open your theme.json to change the colour palette"),
        ("select theme", "select_theme", "Choose a bundled colour theme"),
        ("git diff", "git_diff", "Compare the current file with HEAD, side by side"),
        ("git log", "git_log", "Browse the repository's history: commits, authors, merges, PRs"),
        ("git log (current file)", "git_log_file", "Browse the history of the current file"),
        ("git changes", "git_changes", "List the changed files of the repository"),
        ("git commit", "git_commit", "Commit every change of the repository"),
        ("git push", "git_push", "Push the current branch"),
        ("git pull", "git_pull", "Pull the current branch (fast-forward only)"),
        ("git discard changes", "git_discard", "Put the current file back to its HEAD version"),
        ("git file history", "git_file_history", "Restore an earlier version of the current file"),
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


class ThemeSelected(Message):
    """The theme palette chose the bundled theme ``name``."""

    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name


class ThemeSelectProvider(command.Provider):
    """The bundled themes, the current one marked (see ``theme_select_provider``)."""

    themes: tuple[str, ...] = ()
    current: str = ""

    @classmethod
    def label(cls, name: str) -> str:
        """``name``, with ``(current)`` after the theme in use."""
        return f"{name} (current)" if name == cls.current else name

    def _choose(self, name: str) -> None:
        self.app.post_message(ThemeSelected(name))

    async def discover(self) -> command.Hits:
        for name in self.themes:
            yield command.DiscoveryHit(self.label(name), lambda name=name: self._choose(name))

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for name in self.themes:
            shown = self.label(name)
            if (score := matcher.match(shown)) > 0:
                yield command.Hit(
                    score, matcher.highlight(shown), lambda name=name: self._choose(name)
                )


def theme_select_provider(themes: list[str], current: str) -> type[ThemeSelectProvider]:
    """A provider listing the bundled ``themes``, with ``current`` marked."""
    return type(
        "BoundThemeSelectProvider",
        (ThemeSelectProvider,),
        {"themes": tuple(themes), "current": current},
    )


class RestoreVersionRequested(Message):
    """The file history palette chose a version of ``path``."""

    def __init__(self, path: Path, version: FileVersion) -> None:
        super().__init__()
        self.path = path
        self.version = version


class FileHistoryProvider(command.Provider):
    """Versions of one file, newest first (see ``file_history_provider``)."""

    path: Path = Path(".")
    versions: tuple[FileVersion, ...] = ()

    @staticmethod
    def label(version: FileVersion) -> str:
        return f"{version.short} {version.date} {version.subject}"

    def _choose(self, version: FileVersion) -> None:
        self.app.post_message(RestoreVersionRequested(self.path, version))

    async def discover(self) -> command.Hits:
        for version in self.versions:
            yield command.DiscoveryHit(
                self.label(version), lambda version=version: self._choose(version)
            )

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for version in self.versions:
            shown = self.label(version)
            if (score := matcher.match(shown)) > 0:
                yield command.Hit(
                    score, matcher.highlight(shown), lambda version=version: self._choose(version)
                )


def file_history_provider(path: Path, versions: list[FileVersion]) -> type[FileHistoryProvider]:
    """A provider listing ``versions`` of ``path``."""
    return type(
        "BoundFileHistoryProvider",
        (FileHistoryProvider,),
        {"path": Path(path), "versions": tuple(versions)},
    )


class GitChangesProvider(command.Provider):
    """Changed files of the repository with their git mark (see ``git_changes_provider``)."""

    entries: tuple[tuple[Path, str], ...] = ()
    root: Path = Path(".")

    def label(self, path: Path, mark: str) -> str:
        return f"{mark} {display_path(path, self.root)}"

    def _open(self, path: Path) -> None:
        self.app.post_message(OpenFileRequested(path))

    async def discover(self) -> command.Hits:
        for path, mark in self.entries:
            yield command.DiscoveryHit(self.label(path, mark), lambda path=path: self._open(path))

    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        for path, mark in self.entries:
            shown = self.label(path, mark)
            if (score := matcher.match(shown)) > 0:
                yield command.Hit(
                    score, matcher.highlight(shown), lambda path=path: self._open(path)
                )


def git_changes_provider(entries: list[tuple[Path, str]], root: Path) -> type[GitChangesProvider]:
    """A provider listing ``entries`` (path, mark), shown relative to ``root``."""
    return type(
        "BoundGitChangesProvider",
        (GitChangesProvider,),
        {"entries": tuple(entries), "root": Path(root)},
    )
