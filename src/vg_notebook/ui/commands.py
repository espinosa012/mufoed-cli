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
        app = self.screen.app
        if hasattr(app, "action_open_settings"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            app.action_open_settings()  # pyright: ignore[reportAttributeAccessIssue]
