"""Tab management for the main application."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from textual.css.query import NoMatches
from textual.widgets import TabbedContent

from vg_notebook.documents import EditableDocument
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.ui.widgets import EditorTabPane

if TYPE_CHECKING:
    from textual.app import App


class TabManager:
    """Manages tabs and their associated editors/viewers."""

    def __init__(self, app: App):
        """Initialize the tab manager.

        Args:
            app: The Textual application instance
        """
        self.app = app
        self._open_files: dict[Path, str] = {}
        self._tab_counter = 1
        self._untitled_index = 1

    def get_current_tab_pane(self) -> EditorTabPane | None:
        """Get the currently active tab pane.

        Returns:
            Current EditorTabPane or None if no tabs exist
        """
        try:
            tabs = self.app.query_one("#main-tabs", TabbedContent)
        except NoMatches:
            # Not composed yet, or already torn down (focus events can arrive then).
            return None
        active = tabs.active
        if not active:
            return None
        pane = tabs.get_pane(active)
        # Return None if it's not our custom pane type
        return pane if isinstance(pane, EditorTabPane) else None

    def get_current_content(self):
        """Get the content (editor/viewer) of the current tab.

        Returns:
            The current editor or viewer, or None
        """
        pane = self.get_current_tab_pane()
        if pane is None:
            return None
        return pane.editor

    def find_pane_for_editor(self, editor: EditableDocument) -> EditorTabPane | None:
        """Find the tab pane containing a specific editor.

        Args:
            editor: The editor to search for

        Returns:
            EditorTabPane containing the editor, or None
        """
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        for pane in tabs.query(EditorTabPane):
            if pane.editor is editor:
                return pane
        return None

    def is_file_open(self, file_path: Path) -> bool:
        """Check if a file is already open.

        Args:
            file_path: Path to check

        Returns:
            True if file is open, False otherwise
        """
        return file_path in self._open_files

    def editor_for_path(self, file_path: Path) -> EditableDocument | None:
        """Return the editor registered for ``file_path`` (None if not open or not mounted)."""
        pane_id = self._open_files.get(file_path)
        if pane_id is None:
            return None
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        try:
            pane = tabs.get_pane(pane_id)
        except NoMatches:
            return None
        return pane.editor if isinstance(pane, EditorTabPane) else None

    def register_saved_path(self, editor: EditableDocument, file_path: Path) -> None:
        """Track ``file_path`` as the file of ``editor``'s tab (after "save as")."""
        pane = self.find_pane_for_editor(editor)
        if pane is None or pane.id is None:
            return
        for path, pane_id in list(self._open_files.items()):
            if pane_id == pane.id:
                del self._open_files[path]
        self._open_files[file_path.resolve()] = pane.id

    def move_open_paths(self, source: Path, target: Path) -> int:
        """Point the tabs of ``source`` (or of files inside it) at their new path.

        Unsaved changes are kept; a text editor's language follows the new extension.

        Returns:
            How many tabs were updated.
        """
        base = source.absolute() if source.is_symlink() else source.resolve()
        moved = 0
        for path in self.open_paths_under(source):
            new_path = target / path.relative_to(base)
            pane_id = self._open_files.pop(path)
            self._open_files[new_path] = pane_id
            editor = self.editor_for_path(new_path)
            if editor is None:
                continue
            editor.file_path = new_path
            if isinstance(editor, EditorTextArea):
                editor.set_language_for_path(new_path)
            self.update_tab_label(editor)
            moved += 1
        return moved

    def open_paths_under(self, target: Path) -> list[Path]:
        """Open file paths equal to ``target`` or inside it.

        A symbolic link only covers the link path itself: tabs opened through the
        link are tracked by their resolved path, whose file is not deleted.
        """
        base = target.absolute() if target.is_symlink() else target.resolve()
        return [path for path in self._open_files if path == base or base in path.parents]

    def close_tabs_under(self, target: Path) -> list[Path]:
        """Close (without prompting) every tab whose file is ``target`` or inside it.

        Returns:
            The paths whose tabs were closed.
        """
        return self.close_tabs(self.open_paths_under(target))

    def close_tabs(self, paths: list[Path]) -> list[Path]:
        """Close (without prompting) the tabs of ``paths`` that are open."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        closed = [path for path in paths if path in self._open_files]
        pane_ids = [self._open_files.pop(path) for path in closed]
        if not pane_ids:
            return closed

        async def _remove_all() -> None:
            # One at a time: removing several panes concurrently (the active one
            # among them) makes TabbedContent activate a tab that is going away.
            for pane_id in pane_ids:
                try:
                    await tabs.remove_pane(pane_id)
                except NoMatches:
                    pass

        self.app.run_worker(_remove_all())
        return closed

    def focus_open_file(self, file_path: Path) -> bool:
        """Focus an already-open file tab.

        Args:
            file_path: Path of the file to focus

        Returns:
            True if file was found and focused, False otherwise
        """
        if file_path not in self._open_files:
            return False

        pane_id = self._open_files[file_path]
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        try:
            editor_pane = tabs.get_pane(pane_id)
        except NoMatches:
            # Still being mounted: its own worker shows and focuses it.
            return True
        tabs.show_tab(pane_id)

        if isinstance(editor_pane, EditorTabPane) and editor_pane.editor is not None:
            editor_pane.focus_content()
            return True
        return False

    def add_tab(self, content, label: str, file_path: Path | None = None) -> str:
        """Add a new tab with the given content (mounted, shown and focused in a worker).

        Args:
            content: Editor or viewer widget
            label: Tab label
            file_path: Optional file path for tracking

        Returns:
            The pane ID of the new tab
        """
        pane_id, mount = self._prepare_tab(content, label, file_path)
        self.app.run_worker(mount())
        return pane_id

    async def add_tab_async(self, content, label: str, file_path: Path | None = None) -> str:
        """Like :meth:`add_tab`, but returns once the tab is mounted, shown and focused."""
        pane_id, mount = self._prepare_tab(content, label, file_path)
        await mount()
        return pane_id

    def _prepare_tab(self, content, label: str, file_path: Path | None):
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_id = f"tab-{self._tab_counter}"
        self._tab_counter += 1

        pane = EditorTabPane(label, id=pane_id)
        pane.editor = content
        # Track immediately so a second open request reuses this tab (B2).
        if file_path is not None:
            self._open_files[file_path] = pane_id

        async def _add_and_focus() -> None:
            await tabs.add_pane(pane)
            await pane.mount(content)
            tabs.show_tab(pane_id)
            content.focus()

        return pane_id, _add_and_focus

    def documents(self) -> list[EditorTextArea | CsvEditor]:
        """The document of every tab, in tab order."""
        return [pane.editor for pane in self.panes() if pane.editor is not None]

    def open_paths(self) -> list[Path]:
        """Paths of the files open in tabs."""
        return list(self._open_files)

    async def replace_editor(
        self, old: EditorTextArea | CsvEditor, new: EditorTextArea | CsvEditor
    ) -> EditorTabPane | None:
        """Show ``new`` instead of ``old`` in ``old``'s tab (same tab, same tracked path)."""
        pane = next((p for p in self.panes() if p.editor is old), None)
        if pane is None:
            return None
        pane.editor = new
        await old.remove()
        if pane.split and pane.preview is not None and isinstance(new, EditorTextArea):
            # The split view stays: the new editor goes back to the left of the preview.
            await pane.mount(new, before=pane.preview)
            pane.preview.update_text(new.text)
            return pane
        if pane.split_timer is not None:
            pane.split_timer.stop()
            pane.split_timer = None
        if pane.preview is not None:
            await pane.preview.remove()
            pane.preview = None
        pane.split = False
        pane.remove_class("-split")
        await pane.mount(new)
        return pane

    def panes(self) -> list[EditorTabPane]:
        """The tab panes, in tab order."""
        try:
            tabs = self.app.query_one("#main-tabs", TabbedContent)
        except NoMatches:
            return []
        return list(tabs.query(EditorTabPane))

    def remove_current_tab(self) -> None:
        """Remove the currently active tab."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        content = self.get_current_content()

        file_path = content.file_path if content is not None else None
        if file_path:
            self._open_files.pop(file_path, None)

        active = tabs.active
        if active:

            async def _remove():
                await tabs.remove_pane(active)
                remaining = [pane for pane in tabs.query(EditorTabPane) if pane.id]
                if not remaining:
                    from vg_notebook.ui.widgets import AsciiDirectoryTree

                    self.app.query_one("#sidebar", AsciiDirectoryTree).focus()

            self.app.run_worker(_remove())

    def remove_tab_for_editor(self, editor: EditableDocument) -> None:
        """Remove the tab that contains ``editor`` (not necessarily the active one)."""
        pane = self.find_pane_for_editor(editor)
        if pane is None or pane.id is None:
            return
        pane_id = pane.id
        for path, tracked_id in list(self._open_files.items()):
            if tracked_id == pane_id:
                del self._open_files[path]
        tabs = self.app.query_one("#main-tabs", TabbedContent)

        async def _remove() -> None:
            try:
                await tabs.remove_pane(pane_id)
            except NoMatches:
                return
            if not [p for p in tabs.query(EditorTabPane) if p.id]:
                from vg_notebook.ui.widgets import AsciiDirectoryTree

                self.app.query_one("#sidebar", AsciiDirectoryTree).focus()

        self.app.run_worker(_remove())

    def update_tab_label(self, editor: EditableDocument) -> None:
        """Update a tab's label based on editor state.

        Args:
            editor: The editor whose tab should be updated
        """
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane = self.find_pane_for_editor(editor)

        if pane is not None:
            name = editor.display_name
            suffix = "*" if editor.dirty else ""
            tab_id = pane.id
            if tab_id is None:
                return
            try:
                tab_widget = tabs.get_tab(tab_id)
                tab_widget.label = f"{name}{suffix}"
            except NoMatches:
                # Tab no longer exists - skip update
                pass

    def select_tab_by_index(self, index: int) -> None:
        """Select a tab by its index.

        Args:
            index: Zero-based tab index
        """
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane_id for pane in tabs.query(EditorTabPane) if (pane_id := pane.id)]

        if index < len(pane_ids):
            tabs.show_tab(pane_ids[index])
            pane = tabs.get_pane(pane_ids[index])
            if isinstance(pane, EditorTabPane) and pane.editor is not None:
                pane.focus_content()

    def select_next_tab(self) -> None:
        """Select the next tab (cycles to first if at end)."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane_id for pane in tabs.query(EditorTabPane) if (pane_id := pane.id)]

        if not pane_ids:
            return

        current_index = -1
        if tabs.active:
            try:
                current_pane = tabs.get_pane(tabs.active)
                current_index = pane_ids.index(current_pane.id or "")
            except (NoMatches, ValueError):
                pass

        next_index = (current_index + 1) % len(pane_ids)
        tabs.show_tab(pane_ids[next_index])
        pane = tabs.get_pane(pane_ids[next_index])
        if isinstance(pane, EditorTabPane) and pane.editor is not None:
            pane.focus_content()

    def select_previous_tab(self) -> None:
        """Select the previous tab (cycles to last if at beginning)."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane_id for pane in tabs.query(EditorTabPane) if (pane_id := pane.id)]

        if not pane_ids:
            return

        current_index = -1
        if tabs.active:
            try:
                current_pane = tabs.get_pane(tabs.active)
                current_index = pane_ids.index(current_pane.id or "")
            except (NoMatches, ValueError):
                pass

        prev_index = (current_index - 1) % len(pane_ids)
        tabs.show_tab(pane_ids[prev_index])
        pane = tabs.get_pane(pane_ids[prev_index])
        if isinstance(pane, EditorTabPane) and pane.editor is not None:
            pane.focus_content()

    def get_next_untitled_name(self) -> str:
        """Get the next untitled file name.

        Returns:
            Name like "untitled-1", "untitled-2", etc.
        """
        name = f"untitled-{self._untitled_index}"
        self._untitled_index += 1
        return name

    def get_all_dirty_editors(self) -> list:
        """Get all editors/viewers with unsaved changes.

        Returns:
            List of editors/viewers that are dirty
        """
        dirty_editors = []
        tabs = self.app.query_one("#main-tabs", TabbedContent)

        for pane in tabs.query(EditorTabPane):
            if pane.editor is not None and pane.editor.dirty:
                dirty_editors.append(pane.editor)

        return dirty_editors
