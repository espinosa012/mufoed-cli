"""Tab management for the main application."""

from __future__ import annotations
from pathlib import Path
from typing import TYPE_CHECKING

from textual.widgets import TabbedContent
from textual.css.query import NoMatches

from vg_notebook.editor import EditorTextArea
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
        tabs = self.app.query_one("#main-tabs", TabbedContent)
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

    def get_current_editor(self) -> EditorTextArea | None:
        """Get the current editor if it's an EditorTextArea.
        
        Returns:
            Current EditorTextArea or None
        """
        content = self.get_current_content()
        return content if isinstance(content, EditorTextArea) else None

    def find_pane_for_editor(self, editor) -> EditorTabPane | None:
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

    def remove_file_from_tracking(self, file_path: Path) -> None:
        """Remove a file from the open files tracking.
        
        Args:
            file_path: Path to remove from tracking
        """
        self._open_files.pop(file_path.resolve(), None)

    def close_tab_by_file_path(self, file_path: Path) -> bool:
        """Close tab if file is open.
        
        Args:
            file_path: Path of file whose tab should be closed
            
        Returns:
            True if tab was closed, False if file wasn't open
        """
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        
        # Find pane for this file
        pane_id = self._open_files.get(file_path.resolve())
        if pane_id is None:
            return False
        
        # Check if pane exists
        try:
            pane = tabs.get_pane(pane_id)
        except NoMatches:
            self._open_files.pop(file_path.resolve(), None)
            return False
        
        # Remove the tab
        async def _remove():
            await tabs.remove_pane(pane_id)
        
        self.app.run_worker(_remove())
        self._open_files.pop(file_path.resolve(), None)
        return True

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
        tabs.show_tab(pane_id)
        
        editor_pane = tabs.get_pane(pane_id)
        if isinstance(editor_pane, EditorTabPane) and editor_pane.editor is not None:
            editor_pane.editor.focus()
            return True
        return False

    def add_tab(self, content, label: str, file_path: Path | None = None) -> str:
        """Add a new tab with the given content.
        
        Args:
            content: Editor or viewer widget
            label: Tab label
            file_path: Optional file path for tracking
            
        Returns:
            The pane ID of the new tab
        """
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_id = f"tab-{self._tab_counter}"
        self._tab_counter += 1
        
        pane = EditorTabPane(label, id=pane_id)
        pane.editor = content

        async def _add_and_focus():
            await tabs.add_pane(pane)
            await pane.mount(content)
            tabs.show_tab(pane_id)
            content.focus()
            if file_path is not None:
                self._open_files[file_path] = pane_id

        self.app.run_worker(_add_and_focus())
        return pane_id

    def remove_current_tab(self) -> None:
        """Remove the currently active tab."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        content = self.get_current_content()
        
        if content and getattr(content, "file_path", None):
            self._open_files.pop(content.file_path, None)
        
        active = tabs.active
        if active:
            async def _remove():
                await tabs.remove_pane(active)
                remaining = [pane for pane in tabs.query(EditorTabPane) if pane.id]
                if not remaining:
                    from vg_notebook.ui.widgets import AsciiDirectoryTree
                    self.app.query_one("#sidebar", AsciiDirectoryTree).focus()
            
            self.app.run_worker(_remove())

    def update_tab_label(self, editor) -> None:
        """Update a tab's label based on editor state.
        
        Args:
            editor: The editor whose tab should be updated
        """
        if getattr(editor, "file_path", None) is None:
            return
            
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane = self.find_pane_for_editor(editor)
        
        if pane is not None:
            name = editor.file_path.name
            suffix = "*" if getattr(editor, "dirty", False) else ""
            tab_id = pane.id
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
        pane_ids = [pane.id for pane in tabs.query(EditorTabPane) if pane.id]

        if index < len(pane_ids):
            tabs.show_tab(pane_ids[index])
            pane = tabs.get_pane(pane_ids[index])
            if isinstance(pane, EditorTabPane) and pane.editor is not None:
                pane.editor.focus()

    def select_next_tab(self) -> None:
        """Select the next tab (cycles to first if at end)."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane.id for pane in tabs.query(EditorTabPane) if pane.id]

        if not pane_ids:
            return

        current_index = -1
        if tabs.active:
            try:
                current_pane = tabs.get_pane(tabs.active)
                current_index = pane_ids.index(current_pane.id)
            except (NoMatches, ValueError):
                pass

        next_index = (current_index + 1) % len(pane_ids)
        tabs.show_tab(pane_ids[next_index])
        pane = tabs.get_pane(pane_ids[next_index])
        if isinstance(pane, EditorTabPane) and pane.editor is not None:
            pane.editor.focus()

    def select_previous_tab(self) -> None:
        """Select the previous tab (cycles to last if at beginning)."""
        tabs = self.app.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane.id for pane in tabs.query(EditorTabPane) if pane.id]

        if not pane_ids:
            return

        current_index = -1
        if tabs.active:
            try:
                current_pane = tabs.get_pane(tabs.active)
                current_index = pane_ids.index(current_pane.id)
            except (NoMatches, ValueError):
                pass

        prev_index = (current_index - 1) % len(pane_ids)
        tabs.show_tab(pane_ids[prev_index])
        pane = tabs.get_pane(pane_ids[prev_index])
        if isinstance(pane, EditorTabPane) and pane.editor is not None:
            pane.editor.focus()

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
            if pane.editor is not None and getattr(pane.editor, "dirty", False):
                dirty_editors.append(pane.editor)
        
        return dirty_editors
