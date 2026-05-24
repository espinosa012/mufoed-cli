"""ASCII-styled directory tree widget."""

from __future__ import annotations

from textual.binding import Binding
from textual.widgets import DirectoryTree

from editing.keys import KeyEnum


class AsciiDirectoryTree(DirectoryTree):
    """Directory tree with ASCII icons for terminal-friendly display."""

    ICON_NODE_EXPANDED = "[+] "
    ICON_NODE = "[>] "
    ICON_FILE = "  "

    BINDINGS = [
        *DirectoryTree.BINDINGS,
        Binding(KeyEnum.DELETE, "request_delete_path", show=False, priority=True),
    ]

    def action_request_delete_path(self) -> None:
        """Request the app to prompt for path deletion."""
        if hasattr(self.app, "action_prompt_delete_path"):
            self.app.action_prompt_delete_path()
