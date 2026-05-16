from __future__ import annotations

import sys
import shutil
from pathlib import Path
import csv
import io
import json

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None
from textual.app import App, ComposeResult
from textual import command
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DirectoryTree, Footer, Header, Input, Static, TabbedContent, TabPane
from rich.text import Text

from editor import CsvViewer, EditorTextArea


class AsciiDirectoryTree(DirectoryTree):
    ICON_NODE_EXPANDED = "[+] "
    ICON_NODE = "[>] "
    ICON_FILE = "  "

    BINDINGS = [
        *DirectoryTree.BINDINGS,
        Binding("delete", "request_delete_path", show=False, priority=True),
    ]

    def action_request_delete_path(self) -> None:
        if hasattr(self.app, "action_prompt_delete_path"):
            self.app.action_prompt_delete_path()


class SaveDiscardCancelModal(ModalScreen):
    def __init__(self, filename: str, callback):
        super().__init__()
        self.filename = filename
        self._callback = callback

    def compose(self) -> ComposeResult:
        with Vertical(id="save-modal"):
            yield Static(f"Save changes to '{self.filename}' before closing?", id="save-question")
            with Horizontal(id="save-actions"):
                yield Button("Yes", id="save", variant="default")
                yield Button("No", id="discard", variant="default")

    def on_mount(self) -> None:
        self.query_one("#save", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self._callback("save")
        elif event.button.id == "discard":
            self._callback("discard")
        else:
            self._callback("cancel")
        self.app.pop_screen()

    def on_key(self, event) -> None:
        if event.key == "escape":
            event.stop()
            event.prevent_default()
            self._callback("cancel")
            self.app.pop_screen()
            return
        if event.key in {"tab", "right", "down"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_next()
            return
        if event.key in {"shift+tab", "left", "up"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_previous()


class FilenamePromptModal(ModalScreen):
    CSS = """
    Screen {
        align: center middle;
    }
    #filename-input {
        width: 50;
        max-width: 90%;
    }
    """

    def __init__(self, default_name: str, callback):
        super().__init__()
        self.default_name = default_name
        self._callback = callback

    def compose(self) -> ComposeResult:
        yield Input(value=self.default_name, placeholder="filename", id="filename-input")

    def on_mount(self) -> None:
        self.query_one("#filename-input", Input).focus()

    def _submit(self) -> None:
        name = self.query_one("#filename-input", Input).value.strip()
        if not name:
            self.app.notify("Filename is required", severity="warning")
            return
        self._callback(name)
        self.app.pop_screen()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self._submit()

    def on_key(self, event) -> None:
        if event.key == "escape":
            event.stop()
            event.prevent_default()
            self._callback(None)
            self.app.pop_screen()


class DeleteConfirmModal(ModalScreen):
    CSS = """
    Screen {
        align: center middle;
    }
    #delete-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #delete-actions {
        height: auto;
        margin-top: 1;
    }
    #delete-actions Button {
        width: 1fr;
        margin-right: 1;
    }
    """

    def __init__(self, path: Path, callback):
        super().__init__()
        self.path = path
        self._callback = callback

    def compose(self) -> ComposeResult:
        with Vertical(id="delete-modal"):
            yield Button(f"Delete '{self.path.name}'?", id="delete-title", variant="default", disabled=True)
            with Horizontal(id="delete-actions"):
                yield Button("Yes", id="confirm-delete", variant="default")
                yield Button("No", id="cancel-delete", variant="default")

    def on_mount(self) -> None:
        self.query_one("#confirm-delete", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm-delete":
            self._callback(True)
        elif event.button.id == "cancel-delete":
            self._callback(False)
        self.app.pop_screen()

    def on_key(self, event) -> None:
        if event.key == "escape":
            event.stop()
            event.prevent_default()
            self._callback(False)
            self.app.pop_screen()
            return
        if event.key in {"tab", "right", "down"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_next()
            return
        if event.key in {"shift+tab", "left", "up"}:
            event.stop()
            event.prevent_default()
            self.screen.focus_previous()


class InfoModal(ModalScreen):
    CSS = """
    Screen {
        align: center middle;
    }
    #info-modal {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #info-modal Button {
        width: 1fr;
        margin-top: 1;
    }
    """

    def __init__(self, message: str):
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="info-modal"):
            yield Static(self.message, id="info-message")
            yield Button("OK", id="ok", variant="default")

    def on_mount(self) -> None:
        self.query_one("#ok", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "ok":
            self.app.pop_screen()

    def on_key(self, event) -> None:
        if event.key in {"escape", "enter"}:
            event.stop()
            event.prevent_default()
            self.app.pop_screen()


class SettingsModal(ModalScreen):
    CSS = """
    Screen {
        align: center middle;
    }
    #settings-modal {
        width: 60;
        max-width: 95%;
        height: auto;
        padding: 1 2;
        border: round $panel;
        background: $surface;
    }
    #settings-title {
        margin-bottom: 1;
    }
    #settings-fields {
        height: auto;
    }
    #csv-delimiter {
        width: 10;
    }
    #settings-actions {
        height: auto;
        margin-top: 1;
    }
    #settings-actions Button {
        width: 1fr;
        margin-right: 1;
    }
    """

    def __init__(self, delimiter: str, callback):
        super().__init__()
        self._delimiter = delimiter
        self._callback = callback

    def compose(self) -> ComposeResult:
        with Vertical(id="settings-modal"):
            yield Static("Settings", id="settings-title")
            with Vertical(id="settings-fields"):
                yield Static("CSV delimiter:")
                yield Input(value=self._delimiter, id="csv-delimiter")
            with Horizontal(id="settings-actions"):
                yield Button("Save", id="save-settings", variant="default")
                yield Button("Cancel", id="cancel-settings", variant="default")

    def on_mount(self) -> None:
        self.query_one("#csv-delimiter", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save-settings":
            raw = self.query_one("#csv-delimiter", Input).value
            self._callback(raw)
            return
        self.app.pop_screen()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        raw = self.query_one("#csv-delimiter", Input).value
        self._callback(raw)

    def on_key(self, event) -> None:
        if event.key == "escape":
            event.stop()
            event.prevent_default()
            self.app.pop_screen()


class SettingsCommandProvider(command.Provider):
    async def search(self, query: str) -> command.Hits:
        matcher = self.matcher(query)
        name = "settings"
        if (match := matcher.match(name)) > 0:
            yield command.Hit(match, matcher.highlight(name), self._open_settings, help="Open settings")

    def _open_settings(self) -> None:
        app = self.screen.app
        if hasattr(app, "action_open_settings"):
            app.action_open_settings()


class VgNotebookApp(App):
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
    ]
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
        self._open_files: dict[Path, str] = {}
        self._sidebar_visible = True
        self._untitled_index = 1
        self._tab_counter = 1
        self._root_dir = Path.cwd()
        self._startup_file: Path | None = None
        self._config_path = Path("config.json").resolve()
        self._config = self._load_config()
        self._csv_delimiter = self._config["csv"]["delimiter"]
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
        self._update_status_for_content(self._current_content())

    def action_open_command_palette(self) -> None:
        self.push_screen(command.CommandPalette())

    def action_open_settings(self) -> None:
        def callback(raw: str) -> None:
            delimiter = raw.strip()
            if len(delimiter) != 1:
                self.notify("CSV delimiter must be a single character", severity="warning")
                return
            self._apply_csv_delimiter(delimiter)
            self.pop_screen()

        self.push_screen(SettingsModal(self._csv_delimiter, callback))

    def _open_startup_file(self) -> None:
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

    def _current_editor(self) -> EditorTextArea | None:
        content = self._current_content()
        return content if isinstance(content, EditorTextArea) else None

    def _current_content(self):
        pane = self._current_tab_pane()
        if pane is None:
            return None
        return getattr(pane, "_vg_editor", None)

    def on_tabbed_content_cleared(self, event: TabbedContent.Cleared) -> None:
        self._clear_csv_status()

    def _current_tab_pane(self) -> TabPane | None:
        tabs = self.query_one("#main-tabs", TabbedContent)
        active = tabs.active
        if not active:
            return None
        pane = tabs.get_pane(active)
        return pane

    def update_tab_label(self, editor) -> None:
        if getattr(editor, "file_path", None) is None:
            return
        tabs = self.query_one("#main-tabs", TabbedContent)
        pane = self._find_pane_for_editor(editor)
        if pane is not None:
            name = editor.file_path.name
            suffix = "*" if getattr(editor, "dirty", False) else ""
            tab_id = pane.id
            try:
                tab_widget = tabs.get_tab(tab_id)
                tab_widget.label = f"{name}{suffix}"
            except Exception:
                pass

    def _find_pane_for_editor(self, editor) -> TabPane | None:
        tabs = self.query_one("#main-tabs", TabbedContent)
        for pane in tabs.query(TabPane):
            try:
                ed = getattr(pane, "_vg_editor", None)
                if ed is editor:
                    return pane
            except Exception:
                pass
        return None

    def on_directory_tree_file_selected(
        self, event: DirectoryTree.FileSelected
    ) -> None:
        self._open_file_in_tab(event.path)

    def _open_file_in_tab(self, file_path: Path) -> None:
        file_path = file_path.resolve()
        if file_path in self._open_files:
            pane_id = self._open_files[file_path]
            tabs = self.query_one("#main-tabs", TabbedContent)
            tabs.show_tab(pane_id)
            editor_pane = tabs.get_pane(pane_id)
            if editor_pane:
                ed = getattr(editor_pane, "_vg_editor", None)
                if ed is not None:
                    ed.focus()
                    if isinstance(ed, CsvViewer):
                        self.update_csv_status(ed)
                    else:
                        self._clear_csv_status()
            return

        tabs = self.query_one("#main-tabs", TabbedContent)
        ext = file_path.suffix.lower()
        lang = None
        read_only = False
        try:
            if ext == ".pdf":
                text = self._extract_pdf_text(file_path)
                read_only = True
            else:
                text = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            self.notify(f"Cannot read {file_path}", severity="error")
            return
        except RuntimeError as error:
            self.push_screen(InfoModal(str(error)))
            return

        if ext == ".md":
            lang = "markdown"

        if ext == ".csv":
            csv_rows = self._parse_csv(text, self._csv_delimiter)
            editor = CsvViewer(csv_rows, file_path=file_path, delimiter=self._csv_delimiter)
        else:
            editor = EditorTextArea(text, file_path=file_path, language=lang)
            editor.read_only = read_only
        pane_id = f"tab-{self._tab_counter}"
        self._tab_counter += 1
        pane = TabPane(f"{file_path.name}", id=pane_id)
        pane._vg_editor = editor

        async def _add_and_focus():
            await tabs.add_pane(pane)
            await pane.mount(editor)
            tabs.show_tab(pane_id)
            editor.focus()
            self._open_files[file_path] = pane_id
            if isinstance(editor, CsvViewer):
                self.update_csv_status(editor)
            else:
                self._clear_csv_status()

        self.run_worker(_add_and_focus())

    def action_save_file(self) -> None:
        content = self._current_content()
        if content is None:
            return
        if isinstance(content, CsvViewer):
            if content.file_path is None:
                self._prompt_filename_and_save(content)
                return
            self._save_csv_to_disk(content, content.file_path)
        else:
            editor = content
            if editor.read_only:
                self.notify("This file is read-only", severity="warning")
                return
            if editor.file_path is None:
                self._prompt_filename_and_save(editor)
                return
            self._save_editor_to_disk(editor, editor.file_path)

    def _extract_pdf_text(self, file_path: Path) -> str:
        if pdfplumber is None:
            raise RuntimeError("Cannot open PDF: dependency 'pdfplumber' is not installed.")
        try:
            with pdfplumber.open(file_path) as pdf:
                if self._pdf_is_encrypted(pdf):
                    raise RuntimeError(f"Cannot open PDF '{file_path.name}': file is encrypted or password protected.")

                sections = []
                for index, page in enumerate(pdf.pages, start=1):
                    page_text = page.extract_text(layout=True) or ""
                    sections.append(f"--- Page {index} ---\n{page_text}")
                return "\n\n".join(sections)
        except RuntimeError:
            raise
        except Exception as error:
            raise RuntimeError(f"Cannot open PDF '{file_path.name}': {error}") from error

    def _pdf_is_encrypted(self, pdf) -> bool:
        if bool(getattr(pdf, "is_encrypted", False)):
            return True
        doc = getattr(pdf, "doc", None)
        if doc is None:
            return False
        return bool(getattr(doc, "is_encrypted", False))

    def _parse_csv(self, text: str, delimiter: str) -> list[list[str]]:
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        rows = [list(row) for row in reader]
        if not rows:
            return [[""]]
        return rows

    def action_close_tab(self) -> None:
        content = self._current_content()
        if content is None:
            return
        if getattr(content, "dirty", False):
            self._show_dirty_modal(content, "close")
        else:
            self._remove_current_tab()

    def action_quit(self) -> None:
        dirty_editors = []
        tabs = self.query_one("#main-tabs", TabbedContent)
        for pane in tabs.query(TabPane):
            try:
                ed = getattr(pane, "_vg_editor", None)
                if ed is not None and getattr(ed, "dirty", False):
                    dirty_editors.append(ed)
            except Exception:
                pass

        if dirty_editors:
            self._show_dirty_modal(dirty_editors[0], "quit")
        else:
            self.exit()

    def _show_dirty_modal(self, editor, context: str) -> None:
        fname = editor.file_path.name if editor.file_path else "untitled"

        def callback(result: str):
            if result == "save":
                def after_save(success: bool) -> None:
                    if not success:
                        return
                    self._remove_current_tab()
                    if context == "quit":
                        self.action_quit()

                if editor.file_path is None:
                    self._prompt_filename_and_save(editor, after_save=after_save)
                    return
                if isinstance(editor, CsvViewer):
                    after_save(self._save_csv_to_disk(editor, editor.file_path))
                else:
                    after_save(self._save_editor_to_disk(editor, editor.file_path))
            elif result == "discard":
                editor.dirty = False
                self._remove_current_tab()
                if context == "quit":
                    self.action_quit()
            else:
                pass

        self.push_screen(SaveDiscardCancelModal(fname, callback))

    def _remove_current_tab(self) -> None:
        tabs = self.query_one("#main-tabs", TabbedContent)
        content = self._current_content()
        if content and getattr(content, "file_path", None):
            self._open_files.pop(content.file_path, None)
        active = tabs.active
        if active:
            async def _remove():
                await tabs.remove_pane(active)
                remaining = [pane for pane in tabs.query(TabPane) if pane.id]
                if not remaining:
                    self.query_one("#sidebar", AsciiDirectoryTree).focus()
                    self._clear_csv_status()
            self.run_worker(_remove())

    def action_toggle_sidebar(self) -> None:
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        self._sidebar_visible = not self._sidebar_visible
        if self._sidebar_visible:
            sidebar.remove_class("hidden")
            sidebar.display = True
        else:
            sidebar.add_class("hidden")
            sidebar.display = False

    def action_select_all(self) -> None:
        content = self._current_content()
        if content and hasattr(content, "action_select_all"):
            content.action_select_all()

    def action_undo(self) -> None:
        content = self._current_content()
        if content and hasattr(content, "action_undo"):
            content.action_undo()

    def action_redo(self) -> None:
        content = self._current_content()
        if content and hasattr(content, "action_redo"):
            content.action_redo()

    def action_new_file(self) -> None:
        tabs = self.query_one("#main-tabs", TabbedContent)
        untitled_name = f"untitled-{self._untitled_index}"
        pane_id = f"tab-{self._tab_counter}"
        self._untitled_index += 1
        self._tab_counter += 1

        editor = EditorTextArea("", file_path=None, language=None)
        editor.untitled_name = untitled_name
        pane = TabPane(untitled_name, id=pane_id)
        pane._vg_editor = editor

        async def _add_and_focus():
            await tabs.add_pane(pane)
            await pane.mount(editor)
            tabs.show_tab(pane_id)
            editor.focus()

        self.run_worker(_add_and_focus())

    def action_toggle_focus(self) -> None:
        editor = self._current_content()
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)
        if sidebar.has_focus:
            if editor:
                editor.focus()
        else:
            sidebar.focus()

    def action_prompt_delete_path(self) -> None:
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

    def action_select_tab_1(self) -> None:
        self._select_tab_by_index(0)

    def action_select_tab_2(self) -> None:
        self._select_tab_by_index(1)

    def action_select_tab_3(self) -> None:
        self._select_tab_by_index(2)

    def action_select_tab_4(self) -> None:
        self._select_tab_by_index(3)

    def action_select_tab_5(self) -> None:
        self._select_tab_by_index(4)

    def action_select_tab_6(self) -> None:
        self._select_tab_by_index(5)

    def action_select_tab_7(self) -> None:
        self._select_tab_by_index(6)

    def action_select_tab_8(self) -> None:
        self._select_tab_by_index(7)

    def action_select_tab_9(self) -> None:
        self._select_tab_by_index(8)

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        content = getattr(event.pane, "_vg_editor", None)
        self._update_status_for_content(content)
        if content is not None:
            content.focus()

    def _update_status_for_content(self, content) -> None:
        if isinstance(content, CsvViewer):
            self.update_csv_status(content)
        else:
            self._clear_csv_status()

    def update_csv_status(self, viewer: CsvViewer) -> None:
        try:
            status = self.query_one("#status-bar", Static)
        except Exception:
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

    def _clear_csv_status(self) -> None:
        try:
            status = self.query_one("#status-bar", Static)
        except Exception:
            return
        status.update("")

    def _csv_row_preview(self, viewer: CsvViewer) -> Text | None:
        if viewer.total_rows == 0:
            return None
        row_index = viewer.cursor_row
        col_index = viewer.cursor_column
        values = viewer._row_values_at(row_index)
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

    def _select_tab_by_index(self, index: int) -> None:
        tabs = self.query_one("#main-tabs", TabbedContent)
        pane_ids = [pane.id for pane in tabs.query(TabPane) if pane.id]
        if index < len(pane_ids):
            tabs.show_tab(pane_ids[index])
            pane = tabs.get_pane(pane_ids[index])
            if pane is not None:
                content = getattr(pane, "_vg_editor", None)
                if content is not None:
                    content.focus()

    def _resolve_new_file_path(self, raw_name: str) -> Path | None:
        cleaned = Path(raw_name.strip()).name
        if not cleaned:
            return None
        path = self._root_dir / cleaned
        if path.suffix == "":
            path = path.with_suffix(".md")
        return path

    def _safe_identifier_fragment(self, text: str) -> str:
        cleaned = []
        for char in text:
            if char.isalnum() or char in "_-":
                cleaned.append(char)
            else:
                cleaned.append("-")
        fragment = "".join(cleaned).strip("-_")
        if not fragment:
            return "file"
        return fragment

    def _save_editor_to_disk(self, editor: EditorTextArea, file_path: Path) -> bool:
        existed = file_path.exists()
        try:
            file_path.write_text(editor.text, encoding="utf-8")
        except OSError as e:
            self.notify(f"Save failed: {e}", severity="error")
            return False

        editor.file_path = file_path
        editor.set_language_for_path(file_path)
        editor.mark_saved()
        if not existed and file_path.parent == self._root_dir:
            self._refresh_sidebar()
        self.notify(f"Saved {file_path.name}")
        return True

    def _save_csv_to_disk(self, viewer: CsvViewer, file_path: Path) -> bool:
        existed = file_path.exists()
        try:
            buffer = io.StringIO()
            writer = csv.writer(buffer, delimiter=viewer.delimiter)
            writer.writerow(viewer._header_cache)
            for row_index in range(len(viewer.rows)):
                writer.writerow(viewer._row_values_at(row_index))
            file_path.write_text(buffer.getvalue().rstrip("\n"), encoding="utf-8")
        except OSError as e:
            self.notify(f"Save failed: {e}", severity="error")
            return False

        viewer.file_path = file_path
        viewer.mark_saved()
        if not existed and file_path.parent == self._root_dir:
            self._refresh_sidebar()
        self.notify(f"Saved {file_path.name}")
        return True

    def _refresh_sidebar(self) -> None:
        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)

        async def _reload_tree() -> None:
            await sidebar.reload()

        self.run_worker(_reload_tree())

    def _load_config(self) -> dict:
        default = {"csv": {"delimiter": ","}}
        if not self._config_path.exists():
            return default
        try:
            raw = json.loads(self._config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return default
        if not isinstance(raw, dict):
            return default
        csv_section = raw.get("csv")
        delimiter = default["csv"]["delimiter"]
        if isinstance(csv_section, dict):
            configured = csv_section.get("delimiter")
            if isinstance(configured, str) and len(configured) == 1:
                delimiter = configured
        return {"csv": {"delimiter": delimiter}}

    def _save_config(self) -> None:
        data = {"csv": {"delimiter": self._csv_delimiter}}
        try:
            self._config_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            self.notify("Failed to save config", severity="warning")

    def _apply_csv_delimiter(self, delimiter: str) -> None:
        self._csv_delimiter = delimiter
        self._save_config()
        tabs = self.query_one("#main-tabs", TabbedContent)
        for pane in tabs.query(TabPane):
            viewer = getattr(pane, "_vg_editor", None)
            if isinstance(viewer, CsvViewer):
                viewer.set_delimiter(delimiter)
        content = self._current_content()
        if isinstance(content, CsvViewer):
            self.update_csv_status(content)

    def _prompt_filename_and_save(self, editor, after_save=None) -> None:
        default_name = getattr(editor, "untitled_name", "untitled")

        def callback(raw_name: str | None) -> None:
            if raw_name is None:
                return
            file_path = self._resolve_new_file_path(raw_name)
            if file_path is None:
                self.notify("Filename is required", severity="warning")
                return
            if isinstance(editor, CsvViewer):
                success = self._save_csv_to_disk(editor, file_path)
            else:
                success = self._save_editor_to_disk(editor, file_path)
            if success and after_save is not None:
                after_save(True)

        self.push_screen(FilenamePromptModal(default_name, callback))

    def _delete_path(self, target_path: Path) -> None:
        try:
            if target_path.is_dir():
                shutil.rmtree(target_path)
            else:
                target_path.unlink()
        except OSError as error:
            self.notify(f"Delete failed: {error}", severity="error")
            return

        self.notify(f"Deleted {target_path.name}")
        self._open_files.pop(target_path.resolve(), None)

        sidebar = self.query_one("#sidebar", AsciiDirectoryTree)

        async def _reload_tree() -> None:
            await sidebar.reload()
            sidebar.focus()

        self.run_worker(_reload_tree())


def main() -> None:
    start_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    app = VgNotebookApp(start_path=start_path)
    app.run()


if __name__ == "__main__":
    main()
