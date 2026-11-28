"""vg-notebook main application."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from rich.text import Text
from textual import command
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.css.query import NoMatches
from textual.widgets import DirectoryTree, Footer, Header, Static, TabbedContent

from vg_notebook.documents import (
    CloseRequested,
    ColumnWidthsChanged,
    DocumentStateChanged,
    EditableDocument,
)
from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers.config_manager import ConfigManager
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.managers.tab_manager import TabManager
from vg_notebook.ui.commands import SettingsCommandProvider
from vg_notebook.ui.modals import (
    ConfirmModal,
    DeleteConfirmModal,
    FilenamePromptModal,
    InfoModal,
    SaveDiscardCancelModal,
    SettingsModal,
)
from vg_notebook.ui.modals.settings_modal import parse_delimiter
from vg_notebook.ui.widgets import AsciiDirectoryTree, EditorTabPane

CSV_EXTENSIONS = frozenset({".csv", ".tsv"})
"""File extensions opened with the CSV editor."""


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
        Binding(KeyEnum.CTRL_Q, "quit", "Quit", show=True, key_display="Ctrl+Q"),
        Binding(KeyEnum.CTRL_S, "save_file", "Save", show=True, key_display="Ctrl+S"),
        Binding(KeyEnum.CTRL_W, "close_tab", "Close Tab", show=True, key_display="Ctrl+W"),
        Binding(
            KeyEnum.CTRL_B, "toggle_sidebar", "Toggle Sidebar", show=True, key_display="Ctrl+B"
        ),
        Binding(KeyEnum.CTRL_N, "new_file", "New File", show=True, key_display="Ctrl+N"),
        Binding(KeyEnum.ALT_TAB, "toggle_focus", "Toggle Focus", show=True, key_display="Alt+Tab"),
        Binding(
            KeyEnum.CTRL_P, "open_command_palette", "Command Palette", show=False, priority=True
        ),
        Binding(KeyEnum.CTRL_A, "select_all", "Select All", show=True, key_display="Ctrl+A"),
        Binding(KeyEnum.CTRL_Z, "undo", "Undo", show=True, key_display="Ctrl+Z"),
        Binding(KeyEnum.CTRL_Y, "redo", "Redo", show=True, key_display="Ctrl+Y"),
        Binding(
            KeyEnum.CTRL_COMMA,
            "toggle_csv_view",
            "Toggle CSV View",
            show=True,
            key_display="Ctrl+,",
        ),
        Binding(
            KeyEnum.CTRL_PAGEDOWN, "next_tab", "Next Tab", show=True, key_display="Ctrl+PgDown"
        ),
        Binding(
            KeyEnum.CTRL_PAGEUP, "previous_tab", "Prev Tab", show=True, key_display="Ctrl+PgUp"
        ),
    ]

    # Add tab selection bindings (Ctrl+1 through Ctrl+9)
    CTRL_NUMS = [
        KeyEnum.CTRL_1,
        KeyEnum.CTRL_2,
        KeyEnum.CTRL_3,
        KeyEnum.CTRL_4,
        KeyEnum.CTRL_5,
        KeyEnum.CTRL_6,
        KeyEnum.CTRL_7,
        KeyEnum.CTRL_8,
        KeyEnum.CTRL_9,
    ]
    for i in range(1, 10):
        BINDINGS.append(
            Binding(
                CTRL_NUMS[i - 1],
                f"select_tab_{i}",
                f"Tab {i}",
                show=False,
                priority=True,
            )
        )

    COMMANDS = {SettingsCommandProvider}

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
            yield AsciiDirectoryTree(
                self._root_dir, id="sidebar", width=self.config_manager.sidebar_width
            )
            yield TabbedContent(id="main-tabs")
        yield Static("", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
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
            delimiter = parse_delimiter(raw)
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

    def _create_csv_editor(self, file_path: Path) -> CsvEditor:
        """Read a CSV/TSV file into a CsvEditor (delimiter detected per file).

        Raises:
            OSError: If the file cannot be read
            UnicodeDecodeError: If the file is not valid UTF-8
        """
        document = FileManager.read_csv(file_path, self.config_manager.csv_delimiter)
        stored_widths = self.config_manager.column_widths.get(str(file_path.resolve()))
        return CsvEditor(document=document, file_path=file_path, column_widths=stored_widths)

    @staticmethod
    def _create_text_editor(
        file_path: Path, text: str, lang: str | None, read_only: bool
    ) -> EditorTextArea:
        """Create a text editor widget for a file path."""
        editor = EditorTextArea(text, file_path=file_path, language=lang)
        editor.read_only = read_only
        return editor

    def _open_file_in_tab(self, file_path: Path) -> None:
        """Open a file in a new or existing tab.

        Args:
            file_path: Path to the file to open
        """
        file_path = file_path.resolve()

        # If already open, just focus it
        if self.tab_manager.is_file_open(file_path):
            if self.tab_manager.focus_open_file(file_path):
                self._update_status_for_content(self.tab_manager.get_current_content())
            return

        # Read file content
        ext = file_path.suffix.lower()
        lang = None
        read_only = False

        editor: EditorTextArea | CsvEditor
        try:
            if ext in CSV_EXTENSIONS:
                editor = self._create_csv_editor(file_path)
            else:
                if ext == ".pdf":
                    text = FileManager.extract_pdf_text(file_path)
                    read_only = True
                else:
                    text = FileManager.read_text_file(file_path)
                # Force markdown for .md files
                if ext == ".md":
                    lang = "markdown"
                editor = self._create_text_editor(file_path, text, lang, read_only)
        except (OSError, UnicodeDecodeError):
            self.notify(f"Cannot read {file_path}", severity="error")
            return
        except RuntimeError as error:
            self.push_screen(InfoModal(str(error)))
            return

        # Add to tabs
        self.tab_manager.add_tab(editor, file_path.name, file_path)

        # Update status
        if isinstance(editor, CsvEditor):
            self._update_csv_editor_status(editor)
        else:
            self._clear_csv_status()

    def action_save_file(self) -> None:
        """Save the current file."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return

        # Handle CsvEditor
        if isinstance(content, CsvEditor):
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

    def _save_content(self, content: EditableDocument, file_path: Path) -> bool:
        """Save content to disk.

        Args:
            content: Editor or CSV viewer
            file_path: Path to save to

        Returns:
            True if successful, False otherwise
        """
        try:
            # Check if file exists before saving (for sidebar refresh logic)
            was_new_file = not file_path.exists()
            previous_path = content.file_path

            FileManager.save_document(content, file_path)

            if previous_path != file_path:
                self.tab_manager.register_saved_path(content, file_path)

            # Refresh sidebar if we saved a file under the root directory
            if was_new_file and file_path.is_relative_to(self._root_dir):
                self._refresh_sidebar()

            self.notify(f"Saved {file_path.name}")
            return True
        except OSError as e:
            self.notify(f"Save failed: {e}", severity="error")
            return False

    def _prompt_filename_and_save(
        self,
        editor: EditableDocument,
        after_save: Callable[[bool], None] | None = None,
    ) -> None:
        """Prompt for filename and save.

        Args:
            editor: Editor or viewer to save
            after_save: Optional callback after successful save
        """
        default_name = editor.display_name

        def callback(raw_name: str | None) -> None:
            if raw_name is None:
                return
            file_path = self._resolve_new_file_path(raw_name)
            if file_path is None:
                self.notify("Filename is required", severity="warning")
                return

            if (
                self.tab_manager.is_file_open(file_path)
                and self.tab_manager.editor_for_path(file_path) is not editor
            ):
                self.notify(
                    f"'{file_path.name}' is already open in another tab", severity="warning"
                )
                return

            def save() -> None:
                if self._save_content(editor, file_path) and after_save is not None:
                    after_save(True)

            if file_path.exists():

                def on_overwrite(confirmed: bool) -> None:
                    if confirmed:
                        save()

                self.push_screen(
                    ConfirmModal(f"'{file_path.name}' already exists. Overwrite?", on_overwrite)
                )
                return

            save()

        modal = FilenamePromptModal(default_name, callback)
        self.mount(modal)

    def _resolve_new_file_path(self, raw_name: str) -> Path | None:
        """Resolve a raw filename to a full path.

        Args:
            raw_name: Raw filename from user

        Returns:
            Resolved Path or None if invalid
        """
        cleaned = raw_name.strip()
        if not cleaned:
            return None
        rel = Path(cleaned)
        if not rel.name:
            return None
        path = (self._root_dir / rel).resolve()
        if path.suffix == "":
            path = path.with_suffix(".md")
        return path

    # ==================== Tab Management ====================

    def action_close_tab(self) -> None:
        """Close the current tab."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        if content.dirty:
            self._show_dirty_modal(content, "close")
        else:
            self.tab_manager.remove_current_tab()

    def action_next_tab(self) -> None:
        """Select the next tab."""
        self.tab_manager.select_next_tab()

    def action_previous_tab(self) -> None:
        """Select the previous tab."""
        self.tab_manager.select_previous_tab()

    def action_new_file(self) -> None:
        """Create a new untitled file."""
        untitled_name = self.tab_manager.get_next_untitled_name()
        editor = EditorTextArea("", file_path=None, language=None, untitled_name=untitled_name)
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

    def on_document_state_changed(self, message: DocumentStateChanged) -> None:
        """An editor's dirty state or path changed: refresh its tab label."""
        self.tab_manager.update_tab_label(message.document)

    def on_close_requested(self, message: CloseRequested) -> None:
        """An editor asked to close its tab (Ctrl+W)."""
        message.stop()
        self.action_close_tab()

    def on_column_widths_changed(self, message: ColumnWidthsChanged) -> None:
        """Persist the column widths of a CSV file."""
        self.config_manager.set_column_widths(str(message.file_path), message.widths)

    # Tab selection actions (Ctrl+1 through Ctrl+9) — generated below

    # ==================== CSV View Toggle ====================

    def action_toggle_csv_view(self) -> None:
        """Toggle between CSV grid view and raw text view.

        For CsvEditor, this is handled internally via Ctrl+, binding.
        """
        pane = self.tab_manager.get_current_tab_pane()
        if pane is None or pane.editor is None:
            return

        if isinstance(pane.editor, CsvEditor):
            pane.editor.action_toggle_view()

    # ==================== Editor Actions ====================

    def action_select_all(self) -> None:
        """Select all in current editor."""
        content = self.tab_manager.get_current_content()
        action = getattr(content, "action_select_all", None) if content else None
        if action is not None:
            action()

    def action_undo(self) -> None:
        """Undo in current editor."""
        content = self.tab_manager.get_current_content()
        action = getattr(content, "action_undo", None) if content else None
        if action is not None:
            action()

    def action_redo(self) -> None:
        """Redo in current editor."""
        content = self.tab_manager.get_current_content()
        action = getattr(content, "action_redo", None) if content else None
        if action is not None:
            action()

    # ==================== UI Actions ====================

    def action_toggle_sidebar(self) -> None:
        """Toggle sidebar visibility."""
        self._sidebar_visible = not self._sidebar_visible
        if self._sidebar_visible:
            self._sidebar.remove_class("hidden")
            self._sidebar.display = True
        else:
            self._sidebar.add_class("hidden")
            self._sidebar.display = False

    def action_toggle_focus(self) -> None:
        """Toggle focus between sidebar and editor."""
        editor = self.tab_manager.get_current_content()
        if self._sidebar.has_focus:
            if editor:
                editor.focus()
        else:
            self._sidebar.focus()

    # ==================== Quit & Dirty Handling ====================

    def action_quit(self) -> None:
        """Quit the application, prompting for unsaved changes."""
        dirty_editors = self.tab_manager.get_all_dirty_editors()
        if dirty_editors:
            self._show_dirty_modal(dirty_editors[0], "quit")
        else:
            self.exit()

    def _show_dirty_modal(self, editor: EditableDocument, context: str) -> None:
        """Show modal for handling unsaved changes.

        Args:
            editor: Editor with unsaved changes
            context: Either "close" or "quit"
        """
        fname = editor.file_path.name if editor.file_path else "untitled"
        self.push_screen(
            SaveDiscardCancelModal(
                fname,
                lambda result: self._handle_dirty_result(editor, result, context),
            )
        )

    def _handle_dirty_result(self, editor: EditableDocument, result: str, context: str) -> None:
        """Handle the result of the save/discard/cancel modal."""
        if result == "save":
            self._handle_dirty_save(editor, context)
        elif result == "discard":
            editor.dirty = False
            # The asked-about editor, which is not necessarily the active tab (B3).
            self.tab_manager.remove_tab_for_editor(editor)
            if context == "quit":
                self.action_quit()

    def _handle_dirty_save(self, editor: EditableDocument, context: str) -> None:
        """Save the editor and continue with the original action."""

        def after_save(success: bool) -> None:
            if not success:
                return
            self.tab_manager.remove_tab_for_editor(editor)
            if context == "quit":
                self.action_quit()

        if editor.file_path is None:
            self._prompt_filename_and_save(editor, after_save=after_save)
        elif self._save_content(editor, editor.file_path):
            after_save(True)

    # ==================== File Deletion ====================

    def on_ascii_directory_tree_delete_requested(
        self, message: AsciiDirectoryTree.DeleteRequested
    ) -> None:
        """The sidebar asked to delete the entry under its cursor."""
        self.prompt_delete(message.path)

    def on_ascii_directory_tree_width_changed(
        self, message: AsciiDirectoryTree.WidthChanged
    ) -> None:
        """Persist the sidebar width after a mouse resize."""
        self.config_manager.sidebar_width = message.width

    def prompt_delete(self, target_path: Path) -> None:
        """Ask to delete ``target_path`` (naming open files with unsaved changes)."""
        if target_path == self._root_dir:
            self.notify("Cannot delete the current root directory", severity="warning")
            return

        if not (target_path.exists() or target_path.is_symlink()):
            self.notify("Path does not exist", severity="warning")
            return

        # Computed before deleting: afterwards a symlink can no longer be told apart.
        affected = self.tab_manager.open_paths_under(target_path)
        dirty_names = [
            path.name
            for path in affected
            if (editor := self.tab_manager.editor_for_path(path)) is not None and editor.dirty
        ]

        def callback(confirmed: bool) -> None:
            if confirmed:
                self._delete_path(target_path, affected)

        self.push_screen(DeleteConfirmModal(target_path, callback, dirty_names=dirty_names))

    def _delete_path(self, target_path: Path, affected: list[Path]) -> None:
        """Move a file or directory to the trash, offering permanent deletion if that fails.

        Args:
            target_path: Path to delete
            affected: Open files that are ``target_path`` or inside it
        """
        try:
            FileManager.trash(target_path)
        except OSError as error:

            def on_permanent(confirmed: bool) -> None:
                if not confirmed:
                    return
                try:
                    FileManager.delete_permanently(target_path)
                except OSError as delete_error:
                    self.notify(f"Delete failed: {delete_error}", severity="error")
                    return
                self._finish_delete(target_path, affected)

            self.push_screen(
                ConfirmModal(
                    f"Cannot move '{target_path.name}' to trash: {error}. Delete permanently?",
                    on_permanent,
                )
            )
            return
        self._finish_delete(target_path, affected)

    def _finish_delete(self, target_path: Path, affected: list[Path]) -> None:
        """Close the tabs of what was deleted and refresh the sidebar."""
        self.notify(f"Deleted {target_path.name}")
        self.tab_manager.close_tabs(affected)
        self._refresh_sidebar(focus=True)

    @property
    def _sidebar(self) -> AsciiDirectoryTree:
        return self.query_one("#sidebar", AsciiDirectoryTree)

    def _refresh_sidebar(self, focus: bool = False) -> None:
        """Refresh the directory tree.

        Args:
            focus: If True, focus the sidebar after reload.
        """
        sidebar = self._sidebar

        async def _reload_tree() -> None:
            await sidebar.reload()
            if focus:
                sidebar.focus()

        self.run_worker(_reload_tree())

    # ==================== Status Bar ====================

    def _update_status_for_content(self, content) -> None:
        """Update status bar based on content type.

        Args:
            content: Current editor or viewer
        """
        if isinstance(content, CsvEditor):
            self._update_csv_editor_status(content)
        else:
            self._clear_csv_status()

    def _update_csv_editor_status(self, editor) -> None:
        """Update status bar for CsvEditor.

        Args:
            editor: The CsvEditor
        """
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return

        data = editor.data
        if not data:
            status.update("Rows: 0 | Row: 0")
            return

        row_count = len(data)
        row = editor._grid.cursor_row if editor._current_view == "grid" and editor._grid else 0
        display_row = max(row + 1, 1)
        info = Text(f"Rows: {row_count} | Row: {display_row}")
        if editor._current_view == "grid" and editor._grid and row < len(data):
            row_values = data[row]
            preview = " | ".join(str(v) for v in row_values[:5])
            if len(preview) > 30:
                preview = preview[:30] + "..."
            if preview:
                info.append(" | ")
                info.append(preview)
        status.update(info)

    def _clear_csv_status(self) -> None:
        """Clear the status bar."""
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return
        status.update("")

    # ==================== CSV Delimiter Config ====================

    def _apply_csv_delimiter(self, delimiter: str) -> None:
        """Persist the default CSV delimiter.

        Open CSV files keep their own delimiter; the default only applies to files
        opened later whose delimiter cannot be detected.

        Args:
            delimiter: New default delimiter character
        """
        self.config_manager.csv_delimiter = delimiter


def _make_tab_select_action(n: int):
    def _action(self) -> None:
        self.tab_manager.select_tab_by_index(n - 1)

    return _action


for _i in range(1, 10):
    setattr(VgNotebookApp, f"action_select_tab_{_i}", _make_tab_select_action(_i))


def main() -> None:
    """Entry point for vg-notebook."""
    start_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    app = VgNotebookApp(start_path=start_path)
    app.run()


if __name__ == "__main__":
    main()
