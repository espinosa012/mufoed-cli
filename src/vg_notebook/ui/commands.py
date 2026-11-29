"""Command palette providers."""

from __future__ import annotations

from textual import command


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
