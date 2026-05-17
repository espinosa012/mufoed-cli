"""vg-notebook main application."""

from __future__ import annotations

import sys
import shutil
from pathlib import Path

from textual.app import App, ComposeResult
from textual import command
from textual.binding import Binding
from textual.containers import Horizontal
from textual.css.query import NoMatches
from textual.widgets import DirectoryTree, Footer, Header, Static, TabbedContent
from rich.text import Text

from editor import CsvViewer, EditorTextArea
from managers.config_manager import ConfigManager
from managers.file_manager import FileManager
from managers.tab_manager import TabManager
from ui.modals import (
    SaveDiscardCancelModal,
    FilenamePromptModal,
    DeleteConfirmModal,
    InfoModal,
    SettingsModal,
)
from ui.widgets import AsciiDirectoryTree, EditorTabPane
from ui.commands import SettingsCommandProvider


class VgNotebookApp(App):
    """Terminal-based multi-tab text editor with Markdown focus."""

    CSS = """
    #sidebar {
        width: 24;
        min-width: 16;
        dock: left;
        border-right: thick $panel;
    }
    #sidebar.hidden {
        display: none;
    }
    #main-tabs {
        width: 1fr;
    }
    #save-modal {
        align: center middle;
        padding: 1 2;
        width: 60;
        height: auto;
        border: round $panel;
        background: $surface;
    }
    #save-modal Button {
        width: 1fr;
        margin-right: 1;
    }
    #save-question {
        margin-bottom: 1;
    }
    #save-actions {
        height: auto;
    }
    #status-bar {
        dock: bottom;
        height: 1;
        padding: 0 1;
        color: $text;
        background: $surface;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", show=True, key_display="Ctrl+Q"),
        Binding("ctrl+s", "save_file", "Save", show=True, key_display="Ctrl+S"),
        Binding("ctrl+w", "close_tab", "Close Tab", show=True, key_display="Ctrl+W"),
        Binding("ctrl+b", "toggle_sidebar", "Toggle Sidebar", show=True, key_display="Ctrl+B"),
        Binding("ctrl+n", "new_file", "New File", show=True, key_display="Ctrl+N"),
        Binding("ctrl+t", "toggle_focus", "Toggle Focus", show=True, key_display="Ctrl+T"),
        Binding("ctrl+p", "open_command_palette", "Command Palette", show=False, priority=True),
        Binding("ctrl+a", "select_all", "Select All", show=True, key_display="Ctrl+A"),
        Binding("ctrl+z", "undo", "Undo", show=True, key_display="Ctrl+Z"),
        Binding("ctrl+y", "redo", "Redo", show=True, key_display="Ctrl+Y"),
        Binding("ctrl+comma", "toggle_csv_view", "Toggle CSV View", show=True, key_display="Ctrl+,"),
    ]
    
    # Add tab selection bindings (Ctrl+1 through Ctrl+9)
    for i in range(1, 10):
        BINDINGS.append(
            Binding(
                f"ctrl+{i}",
                f"select_tab_{i}",
                f"Tab {i}",
                show=False,
                priority=True,
            )
        )
    
    COMMANDS = [SettingsCommandProvider]

    def __init__(self, **kwargs):
        start_path = kwargs.pop("start_path", None)
        super().__init__(**kwargs)
        
        # Initialize managers
        self.config_manager = ConfigManager()
        self.tab_manager = TabManager(self)
        
        # UI state
        self._sidebar_visible = True
        self._root_dir = Path.cwd()
        self._startup_file: Path | None = None
        
        # Handle start path
        if start_path is not None:
            resolved = Path(start_path).expanduser().resolve()
            if resolved.is_dir():
                self._root_dir = resolved
            elif resolved.is_file() or not resolved.exists():
                self._root_dir = resolved.parent
                self._startup_file = resolved

    def compose(self) -> ComposeResult:
        yield Header(icon=">")
        with Horizontal():
            yield AsciiDirectoryTree(self._root_dir, id="sidebar")
            yield TabbedContent(id="main-tabs")
        yield Static("", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        self.dark = True
        if self._startup_file is not None:
            self.call_later(self._open_startup_file)
        self._update_status_for_content(self.tab_manager.get_current_content())

    # ==================== Command Palette ====================

    def action_open_command_palette(self) -> None:
        """Open the command palette."""
        self.push_screen(command.CommandPalette())

    def action_open_settings(self) -> None:
        """Open the settings modal."""
        def callback(raw: str) -> None:
            delimiter = raw.strip()
            if len(delimiter) != 1:
                self.notify("CSV delimiter must be a single character", severity="warning")
                return
            self._apply_csv_delimiter(delimiter)
            self.pop_screen()

        self.push_screen(SettingsModal(self.config_manager.csv_delimiter, callback))

    # ==================== File Operations ====================

    def _open_startup_file(self) -> None:
        """Open the file specified at startup."""
        if self._startup_file is None:
            return
        if not self._startup_file.exists():
            try:
                self._startup_file.parent.mkdir(parents=True, exist_ok=True)
                self._startup_file.touch()
            except OSError as error:
                self.notify(f"Cannot create {self._startup_file}: {error}", severity="error")
                return
        self._open_file_in_tab(self._startup_file)

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Handle file selection from directory tree."""
        self._open_file_in_tab(event.path)

    def _open_file_in_tab(self, file_path: Path) -> None:
        """Open a file in a new or existing tab.
        
        Args:
            file_path: Path to the file to open
        """
        file_path = file_path.resolve()
        
        # If already open, just focus it
        if self.tab_manager.is_file_open(file_path):
            if self.tab_manager.focus_open_file(file_path):
                content = self.tab_manager.get_current_content()
                if isinstance(content, CsvViewer):
                    self.update_csv_status(content)
                else:
                    self._clear_csv_status()
            return

        # Read file content
        ext = file_path.suffix.lower()
        lang = None
        read_only = False
        
        try:
            if ext == ".pdf":
                text = FileManager.extract_pdf_text(file_path)
                read_only = True
            else:
                text = FileManager.read_text_file(file_path)
        except (OSError, UnicodeDecodeError):
            self.notify(f"Cannot read {file_path}", severity="error")
            return
        except RuntimeError as error:
            self.push_screen(InfoModal(str(error)))
            return

        # Force markdown for .md files
        if ext == ".md":
            lang = "markdown"

        # Create appropriate editor/viewer
        if ext == ".csv":
            csv_rows = FileManager.parse_csv(text, self.config_manager.csv_delimiter)
            editor = CsvViewer(
                csv_rows, 
                file_path=file_path, 
                delimiter=self.config_manager.csv_delimiter
            )
        else:
            editor = EditorTextArea(text, file_path=file_path, language=lang)
            editor.read_only = read_only

        # Add to tabs
        self.tab_manager.add_tab(editor, file_path.name, file_path)
        
        # Update status
        if isinstance(editor, CsvViewer):
            self.update_csv_status(editor)
        else:
            self._clear_csv_status()

    def action_save_file(self) -> None:
        """Save the current file."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        
        # Handle CSV raw editor
        if isinstance(content, EditorTextArea) and content.csv_source_viewer is not None:
            csv_viewer = content.csv_source_viewer
            if csv_viewer.file_path is None:
                self._prompt_filename_and_save(csv_viewer)
                return
            self._save_content(csv_viewer, csv_viewer.file_path)
        # Handle CSV viewer
        elif isinstance(content, CsvViewer):
            if content.file_path is None:
                self._prompt_filename_and_save(content)
                return
            self._save_content(content, content.file_path)
        # Handle text editor
        else:
            if content.read_only:
                self.notify("This file is read-only", severity="warning")
                return
            if content.file_path is None:
                self._prompt_filename_and_save(content)
                return
            self._save_content(content, content.file_path)

    def _save_content(self, content, file_path: Path) -> bool:
        """Save content to disk.
        
        Args:
            content: Editor or CSV viewer
            file_path: Path to save to
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if isinstance(content, CsvViewer):
                FileManager.save_csv_viewer(content, file_path)
            else:
                FileManager.save_editor(content, file_path)
            
            # Refresh sidebar if needed
            existed = file_path.exists()
            if not existed and file_path.parent == self._root_dir:
                self._refresh_sidebar()
            
            self.notify(f"Saved {file_path.name}")
            return True
        except OSError as e:
            self.notify(f"Save failed: {e}", severity="error")
            return False

    def _prompt_filename_and_save(self, editor, after_save=None) -> None:
        """Prompt for filename and save.
        
        Args:
            editor: Editor or viewer to save
            after_save: Optional callback after successful save
        """
        default_name = getattr(editor, "untitled_name", "untitled")

        def callback(raw_name: str | None) -> None:
            if raw_name is None:
                return
            file_path = self._resolve_new_file_path(raw_name)
            if file_path is None:
                self.notify("Filename is required", severity="warning")
                return
            
            success = self._save_content(editor, file_path)
            if success and after_save is not None:
                after_save(True)

        self.push_screen(FilenamePromptModal(default_name, callback))

    def _resolve_new_file_path(self, raw_name: str) -> Path | None:
        """Resolve a raw filename to a full path.
        
        Args:
            raw_name: Raw filename from user
            
        Returns:
            Resolved Path or None if invalid
        """
        cleaned = Path(raw_name.strip()).name
        if not cleaned:
            return None
        path = self._root_dir / cleaned
        if path.suffix == "":
            path = path.with_suffix(".md")
        return path

    # ==================== Tab Management ====================

    def action_close_tab(self) -> None:
        """Close the current tab."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        if getattr(content, "dirty", False):
            self._show_dirty_modal(content, "close")
        else:
            self.tab_manager.remove_current_tab()

    def action_new_file(self) -> None:
        """Create a new untitled file."""
        untitled_name = self.tab_manager.get_next_untitled_name()
        editor = EditorTextArea("", file_path=None, language=None)
        editor.untitled_name = untitled_name
        self.tab_manager.add_tab(editor, untitled_name)

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        """Handle tab activation."""
        if isinstance(event.pane, EditorTabPane):
            content = event.pane.editor
            self._update_status_for_content(content)
            if content is not None:
                content.focus()

    def on_tabbed_content_cleared(self, event: TabbedContent.Cleared) -> None:
        """Handle all tabs being cleared."""
        self._clear_csv_status()

    def update_tab_label(self, editor) -> None:
        """Update a tab's label (called by editors when dirty state changes).
        
        Args:
            editor: The editor whose tab should be updated
        """
        self.tab_manager.update_tab_label(editor)

    # Tab selection actions (Ctrl+1 through Ctrl+9)
    def action_select_tab_1(self) -> None:
        self.tab_manager.select_tab_by_index(0)

    def action_select_tab_2(self) -> None:
        self.tab_manager.select_tab_by_index(1)

    def action_select_tab_3(self) -> None:
        self.tab_manager.select_tab_by_index(2)

    def action_select_tab_4(self) -> None:
        self.tab_manager.select_tab_by_index(3)

    def action_select_tab_5(self) -> None:
        self.tab_manager.select_tab_by_index(4)

    def action_select_tab_6(self) -> None:
        self.tab_manager.select_tab_by_index(5)

    def action_select_tab_7(self) -> None:
        self.tab_manager.select_tab_by_index(6)

    def action_select_tab_8(self) -> None:
        self.tab_manager.select_tab_by_index(7)

    def action_select_tab_9(self) -> None:
        self.tab_manager.select_tab_by_index(8)

    # ==================== CSV View Toggle ====================

    def action_toggle_csv_view(self) -> None:
        """Toggle between CSV grid view and raw text view."""
        pane = self.tab_manager.get_current_tab_pane()
        if pane is None or pane.editor is None:
            return

        if isinstance(pane.editor, CsvViewer):
            self._switch_to_raw_csv_view(pane, pane.editor)
        elif isinstance(pane.editor, EditorTextArea) and pane.editor.csv_source_viewer is not None:
            self._switch_to_csv_grid_view(pane, pane.editor)

    def _switch_to_raw_csv_view(self, pane: EditorTabPane, csv_viewer: CsvViewer) -> None:
        """Switch from CSV grid to raw text view."""
        if csv_viewer.file_path is None:
            return
        
        csv_text = FileManager.csv_viewer_to_text(csv_viewer)
        raw_editor = EditorTextArea(csv_text, file_path=csv_viewer.file_path)
        raw_editor.csv_source_viewer = csv_viewer
        raw_editor._on_cursor_move = lambda: self._update_csv_raw_status(raw_editor)
        
        pane.raw_csv_editor = csv_viewer
        pane.editor = raw_editor
        csv_viewer.remove()
        
        async def _mount_raw():
            await pane.mount(raw_editor)
            raw_editor.focus()
            self._update_csv_raw_status(raw_editor)
        
        self.run_worker(_mount_raw())

    def _switch_to_csv_grid_view(self, pane: EditorTabPane, raw_editor: EditorTextArea) -> None:
        """Switch from raw text view to CSV grid."""
        if not pane.has_raw_csv_editor():
            return
        
        csv_viewer = pane.raw_csv_editor
        pane.editor = csv_viewer
        pane.clear_raw_csv_editor()
        raw_editor.remove()
        
        async def _mount_csv():
            await pane.mount(csv_viewer)
            csv_viewer.focus()
            self.update_csv_status(csv_viewer)
        
        self.run_worker(_mount_csv())

    # ==================== Editor Actions ====================

    def action_select_all(self) -> None:
        """Select all in current editor."""
        content = self.tab_manager.get_current_content()
        if content and hasattr(content, "action_select_all"):
            content.action_select_all()

    def action_undo(self) -> None:
        """Undo in current editor."""
        content = self.tab_manager.get_current_content()
        if content and hasattr(content, "action_undo"):
            content.action_undo()

    def action_redo(self) -> None:
        """Redo in current editor."""
        content = self.tab_manager.get_current_content()
        if content and hasattr(content, "action_redo"):
            content.action_redo()

    # ==================== UI Actions ====================

    def action_toggle_sidebar(self) -> None:
        """Toggle sidebar visibility."""
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        self._sidebar_visible = not self._sidebar_visible
        if self._sidebar_visible:
            sidebar.remove_class("hidden")
            sidebar.display = True
        else:
            sidebar.add_class("hidden")
            sidebar.display = False

    def action_toggle_focus(self) -> None:
        """Toggle focus between sidebar and editor."""
        editor = self.tab_manager.get_current_content()
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        if sidebar.has_focus:
            if editor:
                editor.focus()
        else:
            sidebar.focus()

    # ==================== Quit & Dirty Handling ====================

    def action_quit(self) -> None:
        """Quit the application, prompting for unsaved changes."""
        dirty_editors = self.tab_manager.get_all_dirty_editors()
        if dirty_editors:
            self._show_dirty_modal(dirty_editors[0], "quit")
        else:
            self.exit()

    def _show_dirty_modal(self, editor, context: str) -> None:
        """Show modal for handling unsaved changes.
        
        Args:
            editor: Editor with unsaved changes
            context: Either "close" or "quit"
        """
        fname = editor.file_path.name if editor.file_path else "untitled"

        def callback(result: str):
            if result == "save":
                def after_save(success: bool) -> None:
                    if not success:
                        return
                    self.tab_manager.remove_current_tab()
                    if context == "quit":
                        self.action_quit()

                if editor.file_path is None:
                    self._prompt_filename_and_save(editor, after_save=after_save)
                    return
                
                if self._save_content(editor, editor.file_path):
                    after_save(True)
            elif result == "discard":
                editor.dirty = False
                self.tab_manager.remove_current_tab()
                if context == "quit":
                    self.action_quit()

        self.push_screen(SaveDiscardCancelModal(fname, callback))

    # ==================== File Deletion ====================

    def action_prompt_delete_path(self) -> None:
        """Prompt to delete a file/directory from sidebar."""
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        node = sidebar.cursor_node
        if node is None or node.data is None:
            return

        target_path = getattr(node.data, "path", None)
        if target_path is None:
            return

        target_path = Path(target_path)
        if target_path == self._root_dir:
            self.notify("Cannot delete the current root directory", severity="warning")
            return

        if not target_path.exists():
            self.notify("Path does not exist", severity="warning")
            return

        def callback(confirmed: bool) -> None:
            if not confirmed:
                return
            self._delete_path(target_path)

        self.push_screen(DeleteConfirmModal(target_path, callback))

    def _delete_path(self, target_path: Path) -> None:
        """Delete a file or directory.
        
        Args:
            target_path: Path to delete
        """
        try:
            if target_path.is_dir():
                shutil.rmtree(target_path)
            else:
                target_path.unlink()
        except OSError as error:
            self.notify(f"Delete failed: {error}", severity="error")
            return

        self.notify(f"Deleted {target_path.name}")
        
        # Remove from open files tracking
        self.tab_manager.remove_file_from_tracking(target_path)
        
        # Refresh sidebar
        self._refresh_sidebar_and_focus()

    def _refresh_sidebar(self) -> None:
        """Refresh the directory tree."""
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        
        async def _reload_tree() -> None:
            await sidebar.reload()
        
        self.run_worker(_reload_tree())

    def _refresh_sidebar_and_focus(self) -> None:
        """Refresh the directory tree and focus it."""
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        
        async def _reload_tree() -> None:
            await sidebar.reload()
            sidebar.focus()
        
        self.run_worker(_reload_tree())

    # ==================== Status Bar ====================

    def _update_status_for_content(self, content) -> None:
        """Update status bar based on content type.
        
        Args:
            content: Current editor or viewer
        """
        if isinstance(content, CsvViewer):
            self.update_csv_status(content)
        elif isinstance(content, EditorTextArea) and content.csv_source_viewer is not None:
            self._update_csv_raw_status(content)
        else:
            self._clear_csv_status()

    def update_csv_status(self, viewer: CsvViewer) -> None:
        """Update status bar for CSV viewer.
        
        Args:
            viewer: The CSV viewer
        """
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return
        
        if viewer.total_rows == 0:
            status.update("Rows: 0 | Row: 0")
            return
        
        row = viewer.cursor_row
        display_row = max(row + 1, 1)
        info = Text(f"Rows: {viewer.total_rows} | Row: {display_row}")
        preview = self._csv_row_preview(viewer)
        if preview:
            info.append(" | ")
            info.append(preview)
        status.update(info)

    def _update_csv_raw_status(self, editor) -> None:
        """Update status bar for CSV raw text view.
        
        Args:
            editor: The raw text editor
        """
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return
        
        viewer = editor.csv_source_viewer
        total = viewer.total_rows
        row, _ = editor.cursor_location
        display_row = max(row + 1, 1)
        status.update(f"Rows: {total} | Row: {display_row}")

    def _clear_csv_status(self) -> None:
        """Clear the status bar."""
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return
        status.update("")

    @staticmethod
    def _csv_row_preview(viewer: CsvViewer) -> Text | None:
        """Generate a preview of the current CSV row.
        
        Args:
            viewer: The CSV viewer
            
        Returns:
            Formatted row preview or None
        """
        if viewer.total_rows == 0:
            return None
        
        row_index = viewer.cursor_row
        col_index = viewer.cursor_column
        values = viewer.get_row_values(row_index)
        delimiter = viewer.delimiter
        preview = Text()
        
        for idx, value in enumerate(values):
            if idx > 0:
                preview.append(delimiter)
            start = len(preview)
            preview.append(value)
            end = len(preview)
            if idx == col_index and end > start:
                preview.stylize("reverse", start, end)
        
        return preview

    # ==================== CSV Delimiter Config ====================

    def _apply_csv_delimiter(self, delimiter: str) -> None:
        """Apply a new CSV delimiter to all open CSV files.
        
        Args:
            delimiter: New delimiter character
        """
        self.config_manager.csv_delimiter = delimiter
        
        tabs = self.query_one("#main-tabs", TabbedContent)
        for pane in tabs.query(EditorTabPane):
            if isinstance(pane.editor, CsvViewer):
                pane.editor.set_delimiter(delimiter)
        
        content = self.tab_manager.get_current_content()
        if isinstance(content, CsvViewer):
            self.update_csv_status(content)


def main() -> None:
    """Entry point for vg-notebook."""
    start_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    app = VgNotebookApp(start_path=start_path)
    app.run()


if __name__ == "__main__":
    main()
