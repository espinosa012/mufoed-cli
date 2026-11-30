"""ASCII-styled directory tree widget."""

from __future__ import annotations

from pathlib import Path

from rich.style import Style
from rich.text import Text
from textual import events
from textual.await_complete import AwaitComplete
from textual.binding import Binding
from textual.message import Message
from textual.widgets import DirectoryTree
from textual.widgets.directory_tree import DirEntry
from textual.widgets.tree import TreeNode

from vg_notebook.editing.keys import KeyEnum
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.theme import load_explorer_styles

GIT_FOLDER_MARK = "•"
FOLDER_MARK_STYLE = Style(dim=True)
"""Style of the folder dot (git marks and the filter match use palette colours)."""


class AsciiDirectoryTree(DirectoryTree):
    """Directory tree with ASCII icons for terminal-friendly display."""

    ICON_NODE_EXPANDED = "[+] "
    ICON_NODE = "[>] "
    ICON_FILE = "  "

    DEFAULT_CSS = """
    AsciiDirectoryTree.-filtering {
        border-top: solid $accent;
        border-title-align: left;
    }
    """

    BINDINGS = [
        *DirectoryTree.BINDINGS,
        Binding(KeyEnum.DELETE, "request_delete_path", show=False, priority=True),
        Binding(KeyEnum.F2, "request_rename", show=False, priority=True),
        Binding(KeyEnum.F4, "request_new_file", show=False, priority=True),
        Binding(KeyEnum.F7, "request_new_folder", show=False, priority=True),
        Binding(KeyEnum.CTRL_RIGHT, "widen_sidebar", show=False, priority=True),
        Binding(KeyEnum.CTRL_LEFT, "narrow_sidebar", show=False, priority=True),
    ]

    WIDTH_STEP = 2

    MIN_WIDTH = 12
    MAX_WIDTH = 60

    class DeleteRequested(Message):
        """The user asked to delete the entry under the cursor."""

        def __init__(self, path: Path) -> None:
            self.path = path
            super().__init__()

    class CreateRequested(Message):
        """The user asked to create a file (or a folder) in ``folder``."""

        def __init__(self, folder: Path, *, is_dir: bool) -> None:
            self.folder = folder
            self.is_dir = is_dir
            super().__init__()

    class RenameRequested(Message):
        """The user asked to rename or move the entry under the cursor."""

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
        self._filter = ""
        self._entries: list[Path] | None = None
        self._restore_open: set[Path] = set()
        self._match_count = 0
        self._git_status: dict[Path, str] = {}
        self._git_dirs: set[Path] = set()
        # Git-mark and filter colours, from the theme palette
        self._styles = load_explorer_styles()

    def on_mount(self) -> None:
        if self._initial_width is not None:
            self.styles.width = self._initial_width
            self.styles.min_width = self.MIN_WIDTH

    # --------------------------------------------------------------------- git

    @property
    def git_status(self) -> dict[Path, str]:
        return dict(self._git_status)

    def set_git_status(self, marks: dict[Path, str]) -> None:
        """Show git marks (absolute path -> letter); folders with changes get a dot."""
        if marks == self._git_status:
            return
        self._git_status = dict(marks)
        root = self._root_path().resolve()
        folders: set[Path] = set()
        for path in marks:
            for parent in path.parents:
                if parent == root or root not in parent.parents:
                    break
                folders.add(parent)
        self._git_dirs = folders
        to_refresh: list[TreeNode[DirEntry]] = [self.root]
        while to_refresh:
            node = to_refresh.pop()
            node.refresh()
            to_refresh.extend(node.children)

    def git_mark(self, path: Path) -> str | None:
        """The mark shown after ``path`` (a letter, the folder dot, or None)."""
        resolved = path.resolve()
        if resolved in self._git_status:
            return self._git_status[resolved]
        if resolved in self._git_dirs:
            return GIT_FOLDER_MARK
        return None

    def render_label(self, node, base_style, style) -> Text:
        label = super().render_label(node, base_style, style)
        if node.data is not None and (self._git_status or self._git_dirs):
            mark = self.git_mark(Path(node.data.path))
            if mark is not None:
                label.append(" ")
                label.append(mark, style=self._styles.git.get(mark, FOLDER_MARK_STYLE))
        return label

    def selected_path(self) -> Path | None:
        """Path of the entry under the cursor (None without one)."""
        node = self.cursor_node
        if node is None or node.data is None:
            return None
        return Path(node.data.path)

    def selected_folder(self) -> Path:
        """The folder under the cursor, the folder of the file under it, or the root."""
        path = self.selected_path()
        if path is None:
            return self._root_path()
        return path if path.is_dir() else path.parent

    def action_request_new_file(self) -> None:
        self.post_message(self.CreateRequested(self.selected_folder(), is_dir=False))

    def action_request_new_folder(self) -> None:
        self.post_message(self.CreateRequested(self.selected_folder(), is_dir=True))

    def action_request_rename(self) -> None:
        path = self.selected_path()
        if path is not None:
            self.post_message(self.RenameRequested(path))

    def action_request_delete_path(self) -> None:
        """Ask the host to delete the entry under the cursor."""
        node = self.cursor_node
        target = getattr(node.data, "path", None) if node is not None and node.data else None
        if target is not None:
            self.post_message(self.DeleteRequested(Path(target)))

    def action_widen_sidebar(self) -> None:
        self._resize_by(self.WIDTH_STEP)

    def action_narrow_sidebar(self) -> None:
        self._resize_by(-self.WIDTH_STEP)

    def _resize_by(self, delta: int) -> None:
        """Change the width by ``delta`` columns (within the limits) and report it."""
        current = self.outer_size.width or self._initial_width or self.MIN_WIDTH
        width = max(self.MIN_WIDTH, min(current + delta, self.MAX_WIDTH))
        if width == current:
            return
        self.styles.width = width
        self.post_message(self.WidthChanged(width))

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if self._resizing:
            return
        right_edge = self.outer_size.width - 1
        if right_edge - 3 <= event.x <= right_edge + 1:
            self._resizing = True
            self._resize_start_x = event.x
            self._resize_start_width = self.outer_size.width
            self.capture_mouse()
            event.stop()

    def on_mouse_up(self, event: events.MouseUp) -> None:
        if self._resizing:
            self.release_mouse()
            self._resizing = False
            self.post_message(self.WidthChanged(self.outer_size.width))
            event.stop()

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if not self._resizing:
            return
        dx = event.x - self._resize_start_x
        new_width = max(self.MIN_WIDTH, min(self._resize_start_width + dx, self.MAX_WIDTH))
        if new_width != self.outer_size.width:
            self.styles.width = new_width

    # ------------------------------------------------------------------ filter

    @property
    def filter_text(self) -> str:
        """The current filter ("" when not filtering)."""
        return self._filter

    @property
    def is_filtering(self) -> bool:
        return bool(self._filter)

    @property
    def match_count(self) -> int:
        return self._match_count

    def on_key(self, event: events.Key) -> None:
        """Type to filter; Backspace edits the filter; Esc clears it."""
        key = event.key
        if self._filter and key == KeyEnum.ESCAPE:
            self._consume(event)
            self.clear_filter()
        elif self._filter and key == KeyEnum.BACKSPACE:
            self._consume(event)
            self.set_filter(self._filter[:-1])
        elif (
            event.is_printable
            and event.character is not None
            and len(event.character) == 1
            and (event.character != " " or self._filter)
        ):
            self._consume(event)
            self.set_filter(self._filter + event.character)

    @staticmethod
    def _consume(event: events.Key) -> None:
        event.stop()
        event.prevent_default()

    def _root_path(self) -> Path:
        """The root folder, spelled like the paths of the tree's nodes."""
        data = self.root.data
        return Path(data.path) if data is not None else Path(self.path)

    def _open_paths(self) -> set[Path]:
        """Folders currently expanded (as DirectoryTree's reload tracks them)."""
        found: set[Path] = set()
        to_check: list[TreeNode[DirEntry]] = [self.root]
        while to_check:
            node = to_check.pop()
            if node.allow_expand and node.is_expanded:
                if node.data is not None:
                    found.add(Path(node.data.path))
                to_check.extend(node.children)
        return found

    def set_filter(self, text: str) -> None:
        """Show only the entries whose name contains ``text`` ("" clears the filter)."""
        if not text:
            self.clear_filter()
            return
        if not self._filter:
            self._restore_open = self._open_paths()
            self._entries = None
        self._filter = text
        self._show_filter()

    def _show_filter(self) -> None:
        root = self._root_path()
        if self._entries is None:
            self._entries = FileManager.list_project_files(root, include_dirs=True)
        needle = self._filter.lower()
        matches = [path for path in self._entries if needle in path.name.lower()]
        self._match_count = len(matches)

        # Build the folder structure first so siblings can be sorted like DirectoryTree.
        children: dict[Path, set[Path]] = {}
        for match in matches:
            chain = [*reversed(match.relative_to(root).parents)][1:]
            previous = root
            for part in [*(root / parent for parent in chain), match]:
                children.setdefault(previous, set()).add(part)
                previous = part

        self.root.remove_children()
        first_match: TreeNode[DirEntry] | None = None
        match_set = set(matches)

        def add(parent: TreeNode[DirEntry], parent_path: Path) -> None:
            nonlocal first_match
            entries = sorted(
                children.get(parent_path, ()),
                key=lambda path: (path not in children and not path.is_dir(), path.name.lower()),
            )
            for path in entries:
                is_dir = path in children or path.is_dir()
                node = parent.add(
                    self._highlight(path.name),
                    data=DirEntry(path, loaded=True),
                    allow_expand=is_dir,
                    expand=is_dir,
                )
                if path in match_set and first_match is None:
                    first_match = node
                add(node, path)

        add(self.root, root)
        self.root.expand()
        self.add_class("-filtering")
        self.border_title = f"filter: {self._filter} ({self._match_count})"
        if first_match is not None:
            # Node lines exist after the next refresh.
            self.call_after_refresh(self.move_cursor, first_match)

    def _highlight(self, name: str) -> Text:
        label = Text(name)
        needle = self._filter.lower()
        lowered = name.lower()
        start = lowered.find(needle)
        while needle and start != -1:
            label.stylize(self._styles.match, start, start + len(needle))
            start = lowered.find(needle, start + len(needle))
        return label

    def clear_filter(self) -> AwaitComplete:
        """Leave the filter: the tree goes back to the folders expanded before it."""
        if not self._filter:
            return AwaitComplete.nothing()
        highlighted = self.cursor_node
        highlighted_path = (
            Path(highlighted.data.path)
            if highlighted is not None and highlighted.data is not None
            else None
        )
        self._filter = ""
        self._entries = None
        self._match_count = 0
        self.remove_class("-filtering")
        self.border_title = None

        # Skeleton of the expanded folders: DirectoryTree's reload reopens them from disk
        # and puts the cursor on the highlighted path (or its nearest visible parent).
        root = self._root_path()
        self.root.remove_children()
        nodes: dict[Path, TreeNode[DirEntry]] = {root: self.root}
        open_paths = sorted(self._restore_open, key=lambda path: len(path.parts))
        for folder in open_paths:
            parent = nodes.get(folder.parent)
            if parent is None or folder == root:
                continue
            nodes[folder] = parent.add(
                folder.name, data=DirEntry(folder, loaded=True), allow_expand=True, expand=True
            )
        self._restore_open = set()
        return AwaitComplete(self._reload_and_focus(highlighted_path))

    async def _reload_and_focus(self, path: Path | None) -> None:
        """Reload from disk, then put the cursor on ``path`` or its nearest visible parent."""
        await self.reload_node(self.root)
        if path is None:
            return
        target = self._visible_node(path)
        if target is not None:
            self.call_after_refresh(self.move_cursor, target)

    def _visible_node(self, path: Path) -> TreeNode[DirEntry] | None:
        """The node of ``path`` if it is visible, else of its nearest visible ancestor."""
        best: TreeNode[DirEntry] | None = None
        node = self.root
        while True:
            best = node
            if node.data is not None and Path(node.data.path) == path:
                return node
            if not node.is_expanded:
                return best
            child = next(
                (
                    c
                    for c in node.children
                    if c.data is not None
                    and (Path(c.data.path) == path or Path(c.data.path) in path.parents)
                ),
                None,
            )
            if child is None:
                return best
            node = child

    def reload(self) -> AwaitComplete:
        """Reload from disk; while filtering, recompute the filter instead of dropping it."""
        if self._filter:
            self._entries = None
            self._show_filter()
            return AwaitComplete.nothing()
        return super().reload()
