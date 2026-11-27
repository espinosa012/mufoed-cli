"""ASCII-styled directory tree widget."""

from __future__ import annotations

from textual import events
from textual.binding import Binding
from textual.widgets import DirectoryTree

from vg_notebook.editing.keys import KeyEnum


class AsciiDirectoryTree(DirectoryTree):
    """Directory tree with ASCII icons for terminal-friendly display."""

    ICON_NODE_EXPANDED = "[+] "
    ICON_NODE = "[>] "
    ICON_FILE = "  "

    BINDINGS = [
        *DirectoryTree.BINDINGS,
        Binding(KeyEnum.DELETE, "request_delete_path", show=False, priority=True),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._resizing = False
        self._resize_start_x = 0
        self._resize_start_width = 0

    def on_mount(self) -> None:
        if hasattr(self.app, "config_manager"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            width = self.app.config_manager.sidebar_width  # pyright: ignore[reportAttributeAccessIssue]
            self.styles.width = width
            self.styles.min_width = 12

    def action_request_delete_path(self) -> None:
        """Request the app to prompt for path deletion."""
        if hasattr(self.app, "action_prompt_delete_path"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            self.app.action_prompt_delete_path()  # pyright: ignore[reportAttributeAccessIssue]

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if self._resizing:
            return
        right_edge = self.size.width - 1
        if right_edge - 3 <= event.x <= right_edge + 1:
            self._resizing = True
            self._resize_start_x = event.x
            self._resize_start_width = self.size.width
            self.capture_mouse()
            event.stop()

    def on_mouse_up(self, event: events.MouseUp) -> None:
        if self._resizing:
            self.release_mouse()
            self._resizing = False
            self._persist_width()
            event.stop()

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if not self._resizing:
            return
        dx = event.x - self._resize_start_x
        new_width = max(12, min(self._resize_start_width + dx, 60))
        if new_width != self.size.width:
            self.styles.width = new_width

    def _persist_width(self) -> None:
        if hasattr(self.app, "config_manager"):
            # TODO(document-model-and-messages): replace duck-typed app access with messages
            self.app.config_manager.sidebar_width = self.size.width  # pyright: ignore[reportAttributeAccessIssue]
