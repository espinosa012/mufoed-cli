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
