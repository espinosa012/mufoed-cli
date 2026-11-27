"""ASCII-styled directory tree widget."""

from __future__ import annotations

from pathlib import Path

from textual import events
from textual.binding import Binding
from textual.message import Message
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

    MIN_WIDTH = 12
    MAX_WIDTH = 60

    class DeleteRequested(Message):
        """The user asked to delete the entry under the cursor."""

        def __init__(self, path: Path) -> None:
            self.path = path
            super().__init__()

    class WidthChanged(Message):
        """The user finished resizing the sidebar with the mouse."""

        def __init__(self, width: int) -> None:
            self.width = width
            super().__init__()

    def __init__(self, path: str | Path, *, width: int | None = None, **kwargs):
        super().__init__(path, **kwargs)
        self._initial_width = width
        self._resizing = False
        self._resize_start_x = 0
        self._resize_start_width = 0

    def on_mount(self) -> None:
        if self._initial_width is not None:
            self.styles.width = self._initial_width
            self.styles.min_width = self.MIN_WIDTH

    def action_request_delete_path(self) -> None:
        """Ask the host to delete the entry under the cursor."""
        node = self.cursor_node
        target = getattr(node.data, "path", None) if node is not None and node.data else None
        if target is not None:
            self.post_message(self.DeleteRequested(Path(target)))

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
            self.post_message(self.WidthChanged(self.size.width))
            event.stop()

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if not self._resizing:
            return
        dx = event.x - self._resize_start_x
        new_width = max(self.MIN_WIDTH, min(self._resize_start_width + dx, self.MAX_WIDTH))
        if new_width != self.size.width:
            self.styles.width = new_width
