"""mufoed-cli main application."""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from dataclasses import replace
from pathlib import Path

from rich.text import Text
from textual import command, events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.coordinate import Coordinate
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import (
    DataTable,
    DirectoryTree,
    Footer,
    Header,
    Static,
    TabbedContent,
    TextArea,
)
from textual.worker import get_current_worker

from mufoed_cli.documents import (
    CloseRequested,
    ColumnWidthsChanged,
    DocumentStateChanged,
    EditableDocument,
)
from mufoed_cli.editing.keys import KeyEnum, platform_keymap, shortcut_label
from mufoed_cli.editing.text_keys import EDITOR_SHORTCUT_IDS
from mufoed_cli.editor import EditorTextArea
from mufoed_cli.editors.csv_editor import CsvEditor, CsvGrid, CsvRawEditor
from mufoed_cli.managers import git, paths
from mufoed_cli.managers.atomic_write import atomic_write_text
from mufoed_cli.managers.backup_manager import Backup, BackupManager
from mufoed_cli.managers.config_manager import ConfigManager, SessionFile
from mufoed_cli.managers.file_manager import FileManager
from mufoed_cli.managers.tab_manager import TabManager
from mufoed_cli.theme import APP_THEME_NAME, ThemeLoader, build_app_theme
from mufoed_cli.theme.loader import available_themes
from mufoed_cli.ui.commands import (
    EditorCommandProvider,
    OpenFileRequested,
    RestoreVersionRequested,
    SaveAsCommandProvider,
    SettingsCommandProvider,
    ThemeSelected,
    file_history_provider,
    file_open_provider,
    git_changes_provider,
    recent_files_provider,
    theme_select_provider,
)
from mufoed_cli.ui.modals import (
    ConfirmModal,
    DeleteConfirmModal,
    FilenamePromptModal,
    GotoLineModal,
    InfoModal,
    SaveDiscardCancelModal,
    SettingsModal,
    TextPromptModal,
)
from mufoed_cli.ui.modals.goto_line_modal import GotoResult
from mufoed_cli.ui.screens import DiffScreen, GitLogScreen
from mufoed_cli.ui.status import branch_status, preview_status, status_for
from mufoed_cli.ui.widgets import AsciiDirectoryTree, EditorTabPane, FindBar, MarkdownPreview

KEY_PATTERN = re.compile(r"[a-z0-9_]+(\+[a-z0-9_]+)*")
"""A key as written in config.json ``keybindings`` (e.g. ``ctrl+k``, ``f2``)."""

GIT_REFRESH_SECONDS = 5.0
"""How often the explorer's git marks are recomputed."""

BACKUP_SECONDS = 5.0
"""How often unsaved text is copied to the backup folder."""

SPLIT_REFRESH_SECONDS = 0.3
"""Pause after the last edit before the split preview renders again."""

DISK_CHECK_SECONDS = 2.0
"""How often open files are checked for changes made outside the app."""

CSV_EXTENSIONS = frozenset({".csv", ".tsv"})
"""File extensions opened with the CSV editor."""

LARGE_FILE_BYTES = 2 * 1024 * 1024
"""Text and CSV files above this size ask before opening (building the editor takes seconds)."""


class MufoedCliApp(App):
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
    /* Not docked: two widgets docked to the bottom overlap, and the Footer
       (docked) would hide the status bar. They stack above the Footer. */
    #workspace {
        height: 1fr;
    }
    /* Live split view: the editor and its Markdown preview side by side. */
    EditorTabPane.-split {
        layout: horizontal;
    }
    EditorTabPane.-split > EditorTextArea {
        width: 1fr;
    }
    EditorTabPane.-split > MarkdownPreview {
        width: 1fr;
        border-left: tall $panel;
    }
    #status-bar {
        height: 1;
        padding: 0 1;
        color: $text;
        background: $surface;
    }
    """

    BINDINGS = [
        Binding(KeyEnum.CTRL_Q, "quit", "Quit", show=True, key_display="Ctrl+Q"),
        Binding(KeyEnum.CTRL_S, "save_file", "Save", show=True, key_display="Ctrl+S"),
        # Only reaches the app in terminals that distinguish it from Ctrl+S (kitty
        # keyboard protocol); "save as" in the command palette always works.
        Binding(KeyEnum.CTRL_SHIFT_S, "save_as", "Save As", show=False, key_display="Ctrl+Shift+S"),
        Binding(KeyEnum.CTRL_W, "close_tab", "Close Tab", show=True, key_display="Ctrl+W"),
        Binding(
            KeyEnum.CTRL_B, "toggle_sidebar", "Toggle Sidebar", show=True, key_display="Ctrl+B"
        ),
        Binding(KeyEnum.CTRL_N, "new_file", "New File", show=True, key_display="Ctrl+N"),
        Binding(
            KeyEnum.ALT_TAB,
            "toggle_focus",
            "Toggle Focus",
            show=True,
            key_display="Alt+Tab",
        ),
        Binding(
            KeyEnum.CTRL_P, "open_command_palette", "Command Palette", show=False, priority=True
        ),
        Binding(KeyEnum.CTRL_A, "select_all", "Select All", show=True, key_display="Ctrl+A"),
        Binding(KeyEnum.CTRL_Z, "undo", "Undo", show=True, key_display="Ctrl+Z"),
        Binding(KeyEnum.CTRL_Y, "redo", "Redo", show=True, key_display="Ctrl+Y"),
        # Ctrl+, only reaches the app in terminals with the kitty keyboard protocol;
        # Ctrl+T reaches it everywhere.
        Binding(
            f"{KeyEnum.CTRL_COMMA},{KeyEnum.CTRL_T}",
            "toggle_view",
            "Toggle View",
            show=True,
            key_display="Ctrl+T",
        ),
        # Priority, so that on macOS the "π" Option+P types (platform_keymap) runs it
        # before the editor inserts it.
        Binding(
            KeyEnum.ALT_P,
            "toggle_split_preview",
            "Split Preview",
            show=False,
            priority=True,
            key_display="Alt+P",
        ),
        Binding(
            KeyEnum.CTRL_O,
            "quick_open",
            "Open File",
            show=False,
            priority=True,
            key_display="Ctrl+O",
        ),
        Binding(KeyEnum.CTRL_F, "find", "Find", show=False, priority=True, key_display="Ctrl+F"),
        Binding(
            KeyEnum.CTRL_R, "replace", "Replace", show=False, priority=True, key_display="Ctrl+R"
        ),
        Binding(
            KeyEnum.CTRL_G,
            "go_to_line",
            "Go to Line",
            show=False,
            priority=True,
            key_display="Ctrl+G",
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

    # Every app binding gets its action as id, so config.json "keybindings" can remap it.
    BINDINGS = [replace(b, id=b.action) if isinstance(b, Binding) else b for b in BINDINGS]

    COMMANDS = {SettingsCommandProvider, SaveAsCommandProvider, EditorCommandProvider}

    _APP_SHORTCUT_ACTIONS: frozenset[str] = frozenset()  # filled in after the class body

    def __init__(self, **kwargs):
        start_path = kwargs.pop("start_path", None)
        super().__init__(**kwargs)
        # The interface theme is built from the palette (Dracula by default)
        self.register_theme(build_app_theme())
        self.theme = APP_THEME_NAME

        # Initialize managers
        self.config_manager = ConfigManager()
        self.tab_manager = TabManager(self)

        # UI state
        self._sidebar_visible = True
        self._root_dir = Path.cwd()
        self._startup_file: Path | None = None
        # Disk signature of each open file when the app last read or wrote it.
        self._disk_signatures: dict[Path, tuple[int, int] | None] = {}
        # Paths waiting for the large-file question or a PDF extraction
        self._opening: set[Path] = set()
        self._reported_clashes: set[frozenset[tuple[str, str]]] = set()
        self._git_repo: Path | None = None
        self._git_branch: git.BranchInfo | None = None
        self.backups = BackupManager()
        self._backed_up: dict[str, int] = {}
        """Backup key -> hash of the text last written for it."""
        self._backup_error_shown = False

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
        with Horizontal(id="workspace"):
            yield AsciiDirectoryTree(
                self._root_dir, id="sidebar", width=self.config_manager.sidebar_width
            )
            yield TabbedContent(id="main-tabs")
        yield FindBar(id="find-bar")
        yield Static("", id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        if self._startup_file is not None:
            self.call_later(self._open_startup_file)
        session_worker = None
        if self._startup_file is None and self.config_manager.session_for(self._root_dir):
            session_worker = self.run_worker(self._restore_session(), group="session")
        self.set_interval(BACKUP_SECONDS, self.backup_unsaved)
        self.run_worker(self._recover_backups(session_worker), group="recovery")
        self.set_interval(DISK_CHECK_SECONDS, self.check_disk_changes)
        if self.config_manager.autosave_seconds > 0:
            self.set_interval(self.config_manager.autosave_seconds, self.autosave)
        self._apply_keymap()
        self._git_repo = git.repo_root(self._root_dir)
        if self._git_repo is not None:
            self.refresh_git_status()
            self.set_interval(GIT_REFRESH_SECONDS, self.refresh_git_status)
        self._refresh_status()

    # ==================== Command Palette ====================

    def action_open_command_palette(self) -> None:
        """Open the command palette."""
        self.push_screen(command.CommandPalette())

    def action_open_settings(self) -> None:
        """Open the settings modal (it validates; None means cancelled)."""

        def on_result(delimiter: str | None) -> None:
            if delimiter is not None:
                self._apply_csv_delimiter(delimiter)

        self.push_screen(SettingsModal(self.config_manager.csv_delimiter), on_result)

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

    def action_quick_open(self) -> None:
        """Fuzzy-find a file of the project and open it (Ctrl+O)."""
        self.push_screen(
            command.CommandPalette(
                providers=[file_open_provider(self._root_dir)], placeholder="Open file…"
            )
        )

    def action_open_recent(self) -> None:
        """Pick one of the recently used files that still exist (palette "open recent")."""
        recent = [Path(p) for p in self.config_manager.recent_files if Path(p).is_file()]
        if not recent:
            self.notify("No recent files")
            return
        self.push_screen(
            command.CommandPalette(
                providers=[recent_files_provider(recent, self._root_dir)],
                placeholder="Open recent…",
            )
        )

    def action_edit_theme(self) -> None:
        """Palette "edit theme": open the user's ``theme.json``, created with the palette.

        A missing file is created with the current palette, ready to change its hex
        colours; an existing one is opened as it is. Changes apply after a restart.
        """
        loader = ThemeLoader()
        path = loader.user_theme_path
        if not path.exists():
            text = json.dumps({"palette": loader.palette()}, indent=4) + "\n"
            try:
                paths.ensure_parent(path)
                atomic_write_text(path, text)
            except OSError as error:
                self.notify(f"Could not create {path.name}: {error}", severity="error")
                return
            self._refresh_sidebar_if_under_root(path)
        self._open_file_in_tab(path)
        self.notify("Theme changes apply after restarting")

    def _refresh_sidebar_if_under_root(self, path: Path) -> None:
        """Show a file the app created in its configuration folder, if the explorer has it."""
        if path.resolve().is_relative_to(self._root_dir.resolve()):
            self._refresh_sidebar()

    def action_select_theme(self) -> None:
        """Palette "select theme": pick one of the bundled themes."""
        current = ThemeLoader().base_name
        self.push_screen(
            command.CommandPalette(
                providers=[theme_select_provider(available_themes(), current)],
                placeholder="Theme…",
            )
        )

    def on_theme_selected(self, message: ThemeSelected) -> None:
        """Store the chosen theme as ``base`` in the user's ``theme.json``.

        The rest of the file is kept; a file that is not a JSON object is left alone.
        """
        path = ThemeLoader().user_theme_path
        created = not path.exists()
        data: dict = {}
        if not created:
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                raw = None
            if not isinstance(raw, dict):
                self.notify(f"Could not update {path.name}: not a JSON object", severity="error")
                return
            data = raw
        data = {"base": message.name, **{k: v for k, v in data.items() if k != "base"}}
        try:
            paths.ensure_parent(path)
            atomic_write_text(path, json.dumps(data, indent=4, ensure_ascii=False) + "\n")
        except OSError as error:
            self.notify(f"Could not update {path.name}: {error}", severity="error")
            return
        if created:
            self._refresh_sidebar_if_under_root(path)
        self.notify(f"Theme {message.name} applies after restarting")
        if data.get("palette"):
            self.notify(
                f"{path.name} has its own palette: its colours override {message.name}'s",
                severity="warning",
            )

    def on_open_file_requested(self, message: OpenFileRequested) -> None:
        """Quick open chose a file."""
        self._open_file_in_tab(message.path)

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Handle file selection from directory tree."""
        self._open_file_in_tab(event.path)

    def _create_csv_editor(self, file_path: Path, text: str | None = None) -> CsvEditor:
        """Read a CSV/TSV file into a CsvEditor (delimiter detected per file).

        With ``text``, the editor shows it as an unsaved change of the file (recovery).

        Raises:
            OSError: If the file cannot be read
            UnicodeDecodeError: If the file is not valid UTF-8
        """
        document = FileManager.read_csv(file_path, self.config_manager.csv_delimiter)
        if text is not None:
            document.set_text(text)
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
        """Open a file the user asked for, in a new or existing tab.

        PDFs are extracted in a thread; text and CSV files above ``LARGE_FILE_BYTES``
        ask first. A path whose question or extraction is pending is ignored.

        Args:
            file_path: Path to the file to open
        """
        file_path = file_path.resolve()

        # If already open, just focus it
        if self.tab_manager.is_file_open(file_path):
            if self.tab_manager.focus_open_file(file_path):
                self._refresh_status()
            return
        if file_path in self._opening:
            return
        if file_path.suffix.lower() == ".pdf":
            self._open_pdf_in_background(file_path)
            return
        size = FileManager.file_size(file_path)
        if size is not None and size > LARGE_FILE_BYTES:
            self._confirm_large_file(file_path, size)
            return
        self._open_now(file_path)

    def _open_now(self, file_path: Path) -> None:
        """Read ``file_path`` and open it in a new tab (it is not open yet)."""
        editor = self._build_editor(file_path)
        if editor is not None:
            self._add_opened_tab(file_path, editor)

    def _add_opened_tab(self, file_path: Path, editor: EditorTextArea | CsvEditor) -> None:
        """Show a freshly built editor for ``file_path`` in a new tab."""
        self.tab_manager.add_tab(editor, file_path.name, file_path)
        self._remember_disk(file_path)
        self.config_manager.add_recent_file(file_path)
        self._refresh_status()

    def _confirm_large_file(self, file_path: Path, size: int) -> None:
        """Ask before opening a file big enough to take seconds to show."""
        self._opening.add(file_path)

        def answered(yes: bool | None) -> None:
            self._opening.discard(file_path)
            if yes and not self.tab_manager.is_file_open(file_path):
                self._open_now(file_path)

        megabytes = size / (1024 * 1024)
        self.push_screen(
            ConfirmModal(
                f"{file_path.name} is {megabytes:.1f} MB and may take a few seconds to open. "
                "Open it?"
            ),
            answered,
        )

    def _open_pdf_in_background(self, file_path: Path) -> None:
        """Extract a PDF's text in a thread, then open it read-only."""
        self._opening.add(file_path)
        self.notify(f"Reading {file_path.name}…")

        def work() -> None:
            worker = get_current_worker()
            text: str | None = None
            error: Exception | None = None
            try:
                # In a separate process: pdfplumber in a thread would hold the GIL
                text = FileManager.extract_pdf_text_isolated(file_path)
            except (OSError, RuntimeError) as exc:
                error = exc
            # The app may be closing (it waits for this thread): calling back would deadlock
            if worker.is_cancelled:
                return
            try:
                self.call_from_thread(self._finish_pdf, file_path, text, error)
            except RuntimeError:
                pass  # The app closed while the PDF was being read

        self.run_worker(work, thread=True, group="pdf", exit_on_error=False)

    def _finish_pdf(self, file_path: Path, text: str | None, error: Exception | None) -> None:
        """Open the extracted PDF text, or report why it could not be read."""
        self._opening.discard(file_path)
        if isinstance(error, RuntimeError):
            self.push_screen(InfoModal(str(error)))
            return
        if error is not None or text is None:
            self.notify(f"Cannot read {file_path}", severity="error")
            return
        if self.tab_manager.is_file_open(file_path):
            return
        self._add_opened_tab(file_path, self._create_text_editor(file_path, text, None, True))

    def _build_editor(self, file_path: Path) -> EditorTextArea | CsvEditor | None:
        """Read ``file_path`` into an editor (None, after telling the user, if it fails)."""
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
            return None
        except RuntimeError as error:
            self.push_screen(InfoModal(str(error)))
            return None

        return editor

    def _start_flow(self, flow) -> None:
        """Run a multi-step dialog flow (only one at a time)."""
        self.run_worker(flow, group="dialog-flow", exclusive=True)

    def action_save_file(self) -> None:
        """Save the current file (asks for a name if it has none)."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        if content.is_read_only:
            self.notify("This file is read-only", severity="warning")
            return
        if content.file_path is None:
            self._start_flow(self._save_as_flow(content))
            return
        self._save_content(content, content.file_path)

    def action_save_as(self) -> None:
        """Save the current tab under a new name, pre-filled with its current path."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        if content.is_read_only:
            self.notify("This file is read-only", severity="warning")
            return
        initial = ""
        if content.file_path is not None:
            path = content.file_path
            initial = str(
                path.relative_to(self._root_dir) if path.is_relative_to(self._root_dir) else path
            )
        self._start_flow(self._save_as_flow(content, initial=initial))

    async def _save_as_flow(self, editor: EditableDocument, *, initial: str = "") -> bool:
        """Ask for a name, check the destination and save. Returns True if saved."""
        raw = await self.push_screen_wait(
            FilenamePromptModal(
                root=self._root_dir, initial=initial, placeholder=editor.display_name
            )
        )
        if raw is None:
            return False
        file_path = self._resolve_new_file_path(raw)
        if file_path is None:
            self.notify("Filename is required", severity="warning")
            return False
        if (
            self.tab_manager.is_file_open(file_path)
            and self.tab_manager.editor_for_path(file_path) is not editor
        ):
            self.notify(f"'{file_path.name}' is already open in another tab", severity="warning")
            return False
        if file_path.exists() and file_path != editor.file_path:
            confirmed = await self.push_screen_wait(
                ConfirmModal(f"'{file_path.name}' already exists. Overwrite?")
            )
            if not confirmed:
                return False
        return self._save_content(editor, file_path)

    def _save_content(
        self, content: EditableDocument, file_path: Path, *, quiet: bool = False
    ) -> bool:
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
            self._remember_disk(file_path)
            self.refresh_git_status()

            if previous_path != file_path:
                self.tab_manager.register_saved_path(content, file_path)
                self.config_manager.add_recent_file(file_path)

            # Refresh sidebar if we saved a file under the root directory
            if was_new_file and file_path.is_relative_to(self._root_dir):
                self._refresh_sidebar()

            if not quiet:
                self.notify(f"Saved {file_path.name}")
            return True
        except OSError as e:
            self.notify(f"Save failed: {e}", severity="error")
            return False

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
        rel = Path(cleaned).expanduser()
        if not rel.name:
            return None
        path = (self._root_dir / rel).resolve()
        if path.suffix == "":
            path = path.with_suffix(".md")
        return path

    # ==================== Explorer Operations ====================

    def _explorer_relative(self, path: Path) -> str:
        """``path`` as typed in the explorer dialogs (relative to the root when inside it)."""
        if path == self._root_dir:
            return ""
        if path.is_relative_to(self._root_dir):
            return path.relative_to(self._root_dir).as_posix()
        return str(path)

    def _explorer_path(self, raw: str) -> Path | None:
        """A dialog answer as an absolute path (relative to the root); None if blank."""
        cleaned = raw.strip()
        if not cleaned:
            return None
        return Path(os.path.normpath(self._root_dir / Path(cleaned).expanduser()))

    def on_ascii_directory_tree_create_requested(
        self, message: AsciiDirectoryTree.CreateRequested
    ) -> None:
        self._prompt_create(message.folder, is_dir=message.is_dir)

    def on_ascii_directory_tree_rename_requested(
        self, message: AsciiDirectoryTree.RenameRequested
    ) -> None:
        self._prompt_move(message.path)

    def action_explorer_new_file(self) -> None:
        self._prompt_create(self._sidebar.selected_folder(), is_dir=False)

    def action_explorer_new_folder(self) -> None:
        self._prompt_create(self._sidebar.selected_folder(), is_dir=True)

    def action_explorer_rename(self) -> None:
        path = self._sidebar.selected_path()
        if path is None:
            self.notify("Select a file or folder in the explorer first", severity="warning")
            return
        self._prompt_move(path)

    def _prompt_create(self, folder: Path, *, is_dir: bool) -> None:
        prefix = self._explorer_relative(folder)
        initial = f"{prefix}/" if prefix else ""

        def create(raw: str | None) -> None:
            path = self._explorer_path(raw) if raw is not None else None
            if path is None:
                return
            if path.exists() or path.is_symlink():
                self.notify(f"{self._explorer_relative(path)} already exists", severity="error")
                return
            try:
                if is_dir:
                    FileManager.create_folder(path)
                else:
                    FileManager.create_file(path)
            except OSError as error:
                self.notify(f"Cannot create {path.name}: {error}", severity="error")
                return
            self._refresh_sidebar()
            if not is_dir:
                self._open_file_in_tab(path)

        title = "New Folder" if is_dir else "New File"
        hint = "Enter: Create | Tab: complete folder | Esc: Cancel"
        self.push_screen(
            FilenamePromptModal(root=self._root_dir, initial=initial, title=title, hint=hint),
            create,
        )

    def _prompt_move(self, source: Path) -> None:
        if source == self._root_dir:
            self.notify("The explorer root cannot be renamed", severity="warning")
            return

        def move(raw: str | None) -> None:
            target = self._explorer_path(raw) if raw is not None else None
            if target is None or target == source:
                return
            if target.exists() or target.is_symlink():
                self.notify(f"{self._explorer_relative(target)} already exists", severity="error")
                return
            if source.is_dir() and not source.is_symlink() and source in target.parents:
                self.notify("A folder cannot be moved inside itself", severity="error")
                return
            try:
                FileManager.move(source, target)
            except OSError as error:
                self.notify(f"Cannot move {source.name}: {error}", severity="error")
                return
            self.tab_manager.move_open_paths(source, target)
            for path in list(self._disk_signatures):
                if path == source or source in path.parents:
                    del self._disk_signatures[path]
                    self._remember_disk(target / path.relative_to(source))
            self._refresh_sidebar()
            self.notify(f"Moved to {self._explorer_relative(target)}")

        hint = "Enter: Move | Tab: complete folder | Esc: Cancel"
        self.push_screen(
            FilenamePromptModal(
                root=self._root_dir,
                initial=self._explorer_relative(source),
                title="Rename / Move",
                hint=hint,
            ),
            move,
        )

    # ==================== Tab Management ====================

    def action_close_tab(self) -> None:
        """Close the current tab."""
        content = self.tab_manager.get_current_content()
        if content is None:
            return
        if content.dirty:
            self._start_flow(self._close_flow(content))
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
            self._close_find_bar()
            self._refresh_status()
            if content is not None:
                event.pane.focus_content()

    def on_tabbed_content_cleared(self, event: TabbedContent.Cleared) -> None:
        """Handle all tabs being cleared."""
        self._refresh_status()

    def on_document_state_changed(self, message: DocumentStateChanged) -> None:
        """An editor's dirty state or path changed: refresh its tab label and the status."""
        self.tab_manager.update_tab_label(message.document)
        self._refresh_status()

    def on_close_requested(self, message: CloseRequested) -> None:
        """An editor asked to close its tab (Ctrl+W)."""
        message.stop()
        self.action_close_tab()

    def on_column_widths_changed(self, message: ColumnWidthsChanged) -> None:
        """Persist the column widths of a CSV file."""
        self.config_manager.set_column_widths(str(message.file_path), message.widths)

    # Tab selection actions (Ctrl+1 through Ctrl+9) — generated below

    # ==================== View Toggle (CSV table/text, Markdown text/preview) ====================

    def action_toggle_view(self) -> None:
        """Ctrl+, / Ctrl+T: CSV table <-> text, Markdown text <-> rendered preview."""
        pane = self.tab_manager.get_current_tab_pane()
        if pane is None or pane.editor is None:
            return
        editor = pane.editor
        if isinstance(editor, CsvEditor):
            editor.action_toggle_view()
        elif isinstance(editor, EditorTextArea) and editor.language == "markdown":
            self._toggle_markdown_preview(pane, editor)

    def action_toggle_word_wrap(self) -> None:
        """Palette "toggle word wrap": acts on the visible text of the active tab."""
        pane = self.tab_manager.get_current_tab_pane()
        if pane is None or pane.previewing:
            return
        editor = pane.editor
        if isinstance(editor, CsvEditor):
            if editor.raw_editor is not None:
                editor.raw_editor.action_toggle_word_wrap()
        elif isinstance(editor, EditorTextArea):
            editor.action_toggle_word_wrap()

    def action_insert_row(self) -> None:
        """Palette "insert row": Alt+Enter in the active CSV table."""
        editor = self.tab_manager.get_current_content()
        grid = editor.grid if isinstance(editor, CsvEditor) else None
        if grid is None:
            self.notify("Insert row works in a CSV table", severity="warning")
            return
        grid.action_insert_row_below()
        grid.focus()

    def action_toggle_csv_view(self) -> None:
        """Former name of :meth:`action_toggle_view` (kept for compatibility)."""
        self.action_toggle_view()

    def _toggle_markdown_preview(self, pane: EditorTabPane, editor: EditorTextArea) -> None:
        if pane.split:
            self._close_split(pane, editor)
        elif pane.preview is not None:
            pane.preview.remove()
            pane.preview = None
            editor.display = True
            editor.focus()
        else:
            preview = MarkdownPreview(editor.text)
            pane.preview = preview
            editor.display = False
            pane.mount(preview)
            # Focusable once mounted.
            self.call_after_refresh(pane.focus_content)
        self._refresh_status()

    def action_toggle_split_preview(self) -> None:
        """Alt+P / Option+P: Markdown text and its live preview side by side, or the text alone."""
        pane = self.tab_manager.get_current_tab_pane()
        if pane is None:
            return
        editor = pane.editor
        if not isinstance(editor, EditorTextArea) or editor.language != "markdown":
            return
        if pane.split:
            self._close_split(pane, editor)
            return
        if pane.preview is None:
            pane.preview = MarkdownPreview(editor.text)
            pane.mount(pane.preview)
        else:
            pane.preview.update_text(editor.text)
        pane.split = True
        pane.add_class("-split")
        editor.display = True
        editor.focus()
        self._refresh_status()
        self.call_after_refresh(self._follow_cursor, pane, editor)

    def _close_split(self, pane: EditorTabPane, editor: EditorTextArea) -> None:
        if pane.split_timer is not None:
            pane.split_timer.stop()
            pane.split_timer = None
        if pane.preview is not None:
            pane.preview.remove()
            pane.preview = None
        pane.split = False
        pane.remove_class("-split")
        editor.display = True
        editor.focus()
        self._refresh_status()

    @staticmethod
    def _split_pane_of(text_area: TextArea) -> EditorTabPane | None:
        """The tab of ``text_area`` if it is an editor shown in the split view."""
        pane = text_area.parent
        if isinstance(pane, EditorTabPane) and pane.split and pane.editor is text_area:
            return pane
        return None

    def on_text_area_changed(self, message: TextArea.Changed) -> None:
        """Refresh a split preview 0.3 s after the last edit."""
        pane = self._split_pane_of(message.text_area)
        if pane is None:
            return
        if pane.split_timer is not None:
            pane.split_timer.stop()
        pane.split_timer = self.set_timer(SPLIT_REFRESH_SECONDS, lambda: self._refresh_split(pane))

    def _refresh_split(self, pane: EditorTabPane) -> None:
        pane.split_timer = None
        editor = pane.editor
        if pane.split and pane.preview is not None and isinstance(editor, EditorTextArea):
            pane.preview.update_text(editor.text)

    def _follow_cursor(self, pane: EditorTabPane, editor: EditorTextArea) -> None:
        """Scroll the split preview to the cursor's relative height."""
        if not pane.split or pane.preview is None:
            return
        last = max(1, editor.document.line_count - 1)
        pane.preview.scroll_to_fraction(editor.cursor_location[0] / last)

    def _active_tab_previewing(self, what: str) -> bool:
        """True (with a hint) when the active tab shows its Markdown preview."""
        pane = self.tab_manager.get_current_tab_pane()
        if pane is not None and pane.previewing:
            self.notify(f"Switch to the text view (Ctrl+T) to {what}", severity="warning")
            return True
        return False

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
        """Quit the application, asking about every file with unsaved changes."""
        # Taken before the quit flow closes the tabs it asks about.
        session = self._session_snapshot()
        dirty_editors = self.tab_manager.get_all_dirty_editors()
        if dirty_editors:
            self._start_flow(self._quit_flow(dirty_editors, session))
        else:
            self._save_session(session)
            self._exit_cleanly()

    async def _resolve_unsaved(self, editor: EditableDocument) -> bool:
        """Ask what to do with ``editor``'s changes. True means "go on" (saved or discarded)."""
        name = editor.file_path.name if editor.file_path else "untitled"
        choice = await self.push_screen_wait(SaveDiscardCancelModal(name))
        if choice == "cancel":
            return False
        if choice == "discard":
            editor.dirty = False
            return True
        if editor.file_path is None:
            return await self._save_as_flow(editor)
        return self._save_content(editor, editor.file_path)

    async def _close_flow(self, editor: EditableDocument) -> None:
        if await self._resolve_unsaved(editor):
            self.tab_manager.remove_tab_for_editor(editor)

    async def _quit_flow(
        self, dirty_editors: list[EditableDocument], session: tuple[list[SessionFile], int]
    ) -> None:
        for editor in dirty_editors:
            if not editor.dirty:
                continue
            if not await self._resolve_unsaved(editor):
                return
            # The asked-about editor, which is not necessarily the active tab (B3).
            self.tab_manager.remove_tab_for_editor(editor)
        self._save_session(session)
        self._exit_cleanly()

    def _exit_cleanly(self) -> None:
        """A normal quit: nothing is left to recover."""
        try:
            self.backups.clear()
        except OSError:
            pass
        self.exit()

    # ==================== Configurable shortcuts ====================

    @classmethod
    def configurable_shortcuts(cls) -> frozenset[str]:
        """Binding ids that config.json ``keybindings`` may remap."""
        app_ids = {b.id for b in cls.BINDINGS if isinstance(b, Binding) and b.id}
        return frozenset(app_ids) | EDITOR_SHORTCUT_IDS

    def _load_keymap(self) -> tuple[dict[str, str], list[str]]:
        """The valid ``keybindings`` (normalized) and the ids that were ignored."""
        known = self.configurable_shortcuts()
        valid: dict[str, str] = {}
        ignored: list[str] = []
        for name, raw in self.config_manager.keybindings.items():
            keys = [key.strip().lower() for key in raw.split(",")]
            if name in known and keys and all(KEY_PATTERN.fullmatch(key) for key in keys):
                valid[name] = ",".join(keys)
            else:
                ignored.append(name)
        return valid, ignored

    @staticmethod
    def _widget_keys() -> dict[str, str]:
        """Keys bound by the editors, the CSV table and the explorer (key -> where)."""
        owners = (
            ("the editor", EditorTextArea),
            ("the CSV text view", CsvRawEditor),
            ("the CSV table", CsvGrid),
            ("the explorer", AsciiDirectoryTree),
        )
        keys: dict[str, str] = {}
        for where, cls in owners:
            for binding in cls.BINDINGS:
                if isinstance(binding, Binding):
                    for key in binding.key.split(","):
                        keys.setdefault(key.strip(), f"{where} ({binding.action})")
        return keys

    def _apply_keymap(self) -> None:
        valid, ignored = self._load_keymap()
        # The platform's extra keys (macOS Option characters) go under the user's:
        # a binding the user remaps keeps only the user's keys.
        keymap = {**platform_keymap(), **valid}
        if keymap:
            self.set_keymap(keymap)
        if valid:
            # Focused widgets win over non-priority app bindings (Textual's precedence).
            priority = {b.id for b in self.BINDINGS if isinstance(b, Binding) and b.priority}
            widget_keys = self._widget_keys()
            for name, keys in sorted(valid.items()):
                if name in priority or name in EDITOR_SHORTCUT_IDS:
                    continue
                for key in keys.split(","):
                    if key in widget_keys:
                        self.notify(
                            f"{key} is also used in {widget_keys[key]}; {name} works elsewhere",
                            severity="warning",
                        )
        if ignored:
            self.notify(
                f"Ignored shortcuts in config.json: {', '.join(sorted(ignored))}",
                severity="warning",
            )

    def get_key_display(self, binding: Binding) -> str:
        """Footer labels: ``Alt+`` reads ``Option+`` on macOS."""
        return shortcut_label(super().get_key_display(binding))

    def handle_bindings_clash(self, clashed_bindings: set[Binding], node) -> None:
        """A remapped key took another binding's key: tell the user once."""
        key = frozenset((b.key, b.action) for b in clashed_bindings)
        if key in self._reported_clashes:
            return
        self._reported_clashes.add(key)
        for binding in clashed_bindings:
            self.notify(
                f"Shortcut clash: {binding.key} ({binding.action} is no longer bound)",
                severity="warning",
            )

    # ==================== Git ====================

    def refresh_git_status(self) -> None:
        """Recompute the explorer's git marks in a thread (one at a time)."""
        repo = self._git_repo
        if repo is None:
            return

        def work() -> None:
            marks = git.status(repo)
            branch = git.branch_info(repo)
            self.call_from_thread(self._show_git_status, marks, branch)

        self.run_worker(work, thread=True, group="git", exclusive=True)

    def _show_git_status(
        self, marks: dict[Path, str], branch: git.BranchInfo | None = None
    ) -> None:
        try:
            self._sidebar.set_git_status(marks)
        except NoMatches:
            pass
        if branch != self._git_branch:
            self._git_branch = branch
            self._refresh_status()

    def action_git_changes(self) -> None:
        """Palette "git changes": pick one of the repository's changed files to open it."""
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return
        entries = sorted(
            ((path, mark) for path, mark in git.status(repo).items() if path.is_file()),
            key=lambda entry: (
                entry[0].relative_to(repo).as_posix().lower()
                if entry[0].is_relative_to(repo)
                else str(entry[0])
            ),
        )
        if not entries:
            self.notify("No changes")
            return
        self.push_screen(
            command.CommandPalette(
                providers=[git_changes_provider(entries, repo)], placeholder="Changed files…"
            )
        )

    def action_git_diff(self) -> None:
        """Palette "git diff": HEAD against the active tab's text, side by side."""
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return
        content = self.tab_manager.get_current_content()
        path = content.file_path if content is not None else None
        if content is None or path is None:
            self.notify("No file to diff", severity="warning")
            return
        shown = Path(path).resolve()
        if not shown.is_relative_to(repo):
            self.notify(f"{path.name} is not in the repository", severity="warning")
            return
        relative = shown.relative_to(repo).as_posix()
        old_bytes = b""
        if git.is_tracked(repo, shown):
            data = git.show_file(repo, "HEAD", relative)
            if data is None:
                self.notify(f"Cannot get the diff of {path.name}", severity="error")
                return
            old_bytes = data
        old = git.decode_text(old_bytes)
        new = content.text_to_save()
        if old is not None and old.replace("\r\n", "\n") == new.replace("\r\n", "\n"):
            self.notify(f"No changes in {path.name}")
            return
        self.push_screen(
            DiffScreen(f"Diff: {relative}", old, new, old_label="HEAD", new_label="Editor")
        )

    def action_git_log(self) -> None:
        """Palette "git log": the repository's history (JetBrains-like log)."""
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return
        if not git.has_commits(repo) and not git.local_changes(repo):
            self.notify("No history")
            return
        self.push_screen(GitLogScreen(repo))

    def action_git_log_file(self) -> None:
        """Palette "git log (current file)": the history of the active tab's file."""
        target = self._git_file()
        if target is None:
            return
        repo, path = target
        if not git.file_log(repo, path, limit=1):
            self.notify(f"No history for {path.name}")
            return
        self.push_screen(GitLogScreen(repo, path=path))

    def _git_file(self) -> tuple[Path, Path] | None:
        """(repository, resolved path of the active tab's file), or None after warning."""
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return None
        content = self.tab_manager.get_current_content()
        path = content.file_path if content is not None else None
        if path is None:
            self.notify("The current tab has no file", severity="warning")
            return None
        return repo, Path(path).resolve()

    def action_git_commit(self) -> None:
        """Palette "git commit": commit every change of the repository."""
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return
        self._start_flow(self._commit_flow(repo))

    async def _commit_flow(self, repo: Path) -> None:
        if not await asyncio.to_thread(git.status, repo):
            self.notify("Nothing to commit")
            return
        dirty = [document for document in self.tab_manager.documents() if document.dirty]
        if dirty:
            names = ", ".join(document.display_name for document in dirty)
            go_on = await self.push_screen_wait(
                ConfirmModal(f"Unsaved changes in {names} won't be committed. Commit anyway?")
            )
            if not go_on:
                return
        message = await self.push_screen_wait(
            TextPromptModal(
                "Commit message",
                placeholder="What changed?",
                required="A commit message is required",
            )
        )
        if not message:
            return
        result = await asyncio.to_thread(git.commit_all, repo, message)
        if result.ok:
            self.notify(f"Committed {result.output}: {message}")
        else:
            self.notify(f"Commit failed: {result.error}", severity="error")
        self.refresh_git_status()

    def action_git_push(self) -> None:
        """Palette "git push", in a thread."""
        self._git_remote("push")

    def action_git_pull(self) -> None:
        """Palette "git pull" (fast-forward only), in a thread; open tabs follow the disk."""
        self._git_remote("pull")

    def _git_remote(self, operation: str) -> None:
        repo = self._git_repo
        if repo is None:
            self.notify("Not in a git repository", severity="warning")
            return
        run = git.push if operation == "push" else git.pull
        self.notify(f"{operation.capitalize()}ing…")

        def work() -> None:
            result = run(repo)
            self.call_from_thread(self._git_remote_done, operation, result)

        self.run_worker(work, thread=True, group="git-remote", exclusive=True)

    def _git_remote_done(self, operation: str, result: git.GitResult) -> None:
        if not result.ok:
            self.notify(f"{operation.capitalize()} failed: {result.error}", severity="error")
            return
        self.notify(f"{operation.capitalize()}ed")
        self.refresh_git_status()
        if operation == "pull":
            self.check_disk_changes()

    def action_git_discard(self) -> None:
        """Palette "git discard changes": put the active file back to HEAD."""
        target = self._git_file()
        if target is None:
            return
        repo, path = target
        if not git.is_tracked(repo, path):
            self.notify(f"{path.name} is not tracked by git", severity="warning")
            return
        if path not in git.status(repo):
            self.notify(f"No changes in {path.name}")
            return
        self._start_flow(self._discard_flow(repo, path))

    async def _discard_flow(self, repo: Path, path: Path) -> None:
        confirmed = await self.push_screen_wait(
            ConfirmModal(
                f"Discard every change to {path.name} since the last commit? This cannot be undone."
            )
        )
        if not confirmed:
            return
        result = await asyncio.to_thread(git.discard, repo, path)
        if not result.ok:
            self.notify(f"Discard failed: {result.error}", severity="error")
            return
        await self._reload_tab(path, notify=False)
        self.notify(f"Discarded the changes to {path.name}")
        self.refresh_git_status()

    def action_git_file_history(self) -> None:
        """Palette "git file history": pick a version of the active file to restore."""
        target = self._git_file()
        if target is None:
            return
        repo, path = target
        versions = git.file_log(repo, path)
        if not versions:
            self.notify(f"No history for {path.name}")
            return
        self.push_screen(
            command.CommandPalette(
                providers=[file_history_provider(path, versions)],
                placeholder=f"Restore {path.name} from…",
            )
        )

    def on_restore_version_requested(self, message: RestoreVersionRequested) -> None:
        repo = self._git_repo
        if repo is not None:
            self._start_flow(self._restore_flow(repo, message.path, message.version))

    async def _restore_flow(self, repo: Path, path: Path, version: git.FileVersion) -> None:
        confirmed = await self.push_screen_wait(
            ConfirmModal(
                f"Replace {path.name} with its version from {version.short} "
                f"({version.subject})? Changes that are not committed will be lost."
            )
        )
        if not confirmed:
            return
        text = await asyncio.to_thread(git.show_version, repo, version)
        if text is None:
            self.notify(f"Cannot read {path.name} from {version.short}", severity="error")
            return
        try:
            atomic_write_text(path, text, newline="")
        except OSError as error:
            self.notify(f"Restore failed: {error}", severity="error")
            return
        await self._reload_tab(path, notify=False)
        self.notify(f"Restored {path.name} from {version.short}")
        self.refresh_git_status()

    # ==================== Backups ====================

    def backup_unsaved(self) -> None:
        """Copy the text of unsaved, writable tabs to the backup folder (only when it changed)."""
        live: dict[str, EditableDocument] = {}
        for document in self.tab_manager.documents():
            if document.dirty and not document.is_read_only:
                live[f"{id(document):x}"] = document
        try:
            for key in [key for key in self._backed_up if key not in live]:
                self.backups.remove(key)
                del self._backed_up[key]
            for key, document in live.items():
                text = document.text_to_save()
                if self._backed_up.get(key) == hash(text):
                    continue
                self.backups.write(key, document.file_path, document.display_name, text)
                self._backed_up[key] = hash(text)
        except OSError as error:
            if not self._backup_error_shown:
                self._backup_error_shown = True
                self.notify(f"Cannot write backups: {error}", severity="warning")

    async def _recover_backups(self, session_worker=None) -> None:
        """Offer the backups left by an instance that did not quit normally."""
        if session_worker is not None:
            await session_worker.wait()
        orphans = await asyncio.to_thread(self.backups.orphans)
        if not orphans:
            return
        recover = await self.push_screen_wait(
            ConfirmModal(
                f"Recover {len(orphans)} unsaved document(s) from a session that did not "
                "end properly? No discards them."
            )
        )
        if recover:
            for backup in orphans:
                await self._recover(backup)
            self._refresh_status()
            self.notify(f"Recovered {len(orphans)} document(s): save them to keep them")
        self.backups.discard(orphans)

    async def _recover(self, backup: Backup) -> None:
        """Open ``backup``'s text as an unsaved change of its file (or of an untitled tab)."""
        path = backup.path.resolve() if backup.path is not None else None
        pending: str | None = backup.text
        editor: EditorTextArea | CsvEditor | None = None
        if path is not None and path.is_file():
            if path.suffix.lower() in CSV_EXTENSIONS:
                try:
                    editor = self._create_csv_editor(path, backup.text)
                    pending = None
                except (OSError, UnicodeDecodeError):
                    editor = None
            else:
                editor = self._build_editor(path)
            if editor is None or editor.is_read_only:
                return
            old = self.tab_manager.editor_for_path(path)
            if isinstance(old, EditorTextArea | CsvEditor):
                await self.tab_manager.replace_editor(old, editor)
                self.tab_manager.update_tab_label(editor)
            else:
                await self.tab_manager.add_tab_async(editor, path.name, path)
            self._remember_disk(path)
        else:
            language = "markdown" if path is not None and path.suffix.lower() == ".md" else None
            if path is None:
                name = self.tab_manager.get_next_untitled_name()
                editor = EditorTextArea("", file_path=None, language=language, untitled_name=name)
                await self.tab_manager.add_tab_async(editor, name)
            else:
                editor = EditorTextArea("", file_path=path, language=language)
                await self.tab_manager.add_tab_async(editor, path.name, path)
        if pending is not None and isinstance(editor, EditorTextArea):
            editor.replace(pending, (0, 0), editor.document.end)
            editor.cursor_location = (0, 0)

    # ==================== Changes on disk ====================

    def _remember_disk(self, path: Path) -> None:
        self._disk_signatures[path.resolve()] = FileManager.disk_signature(path)

    def check_disk_changes(self) -> None:
        """Reload, or ask about, open files changed on disk by something else."""
        if isinstance(self.screen, ModalScreen):
            return
        open_paths = set(self.tab_manager.open_paths())
        for path in list(self._disk_signatures):
            if path not in open_paths:
                del self._disk_signatures[path]
        for path in sorted(open_paths):
            if path not in self._disk_signatures:
                continue
            known = self._disk_signatures[path]
            current = FileManager.disk_signature(path)
            if current == known:
                continue
            self._disk_signatures[path] = current
            if current is None:
                self.notify(f"{path.name} was deleted on disk", severity="warning")
                continue
            editor = self.tab_manager.editor_for_path(path)
            if editor is None:
                continue
            if not editor.dirty:
                self.run_worker(self._reload_tab(path, notify=True))
                continue

            def answer(reload: bool | None, path: Path = path) -> None:
                if reload:
                    self.run_worker(self._reload_tab(path, notify=False))

            self.push_screen(
                ConfirmModal(f"{path.name} changed on disk. Reload and lose your changes?"),
                answer,
            )
            return  # One question at a time; the next check sees the others.

    def autosave(self) -> None:
        """Quietly save named, dirty, writable tabs whose file did not change on disk."""
        if isinstance(self.screen, ModalScreen):
            return
        for document in self.tab_manager.documents():
            path = document.file_path
            if path is None or not document.dirty or document.is_read_only:
                continue
            resolved = path.resolve()
            known = self._disk_signatures.get(resolved)
            if known is not None and FileManager.disk_signature(resolved) != known:
                continue  # Changed outside the app: check_disk_changes asks about it.
            self._save_content(document, path, quiet=True)

    async def _reload_tab(self, path: Path, *, notify: bool) -> None:
        """Replace the editor of ``path``'s tab with a fresh one read from disk."""
        old = self.tab_manager.editor_for_path(path)
        if not isinstance(old, EditorTextArea | CsvEditor):
            return
        cursor = old.cursor_location if isinstance(old, EditorTextArea) else None
        was_active = self.tab_manager.get_current_content() is old
        new = self._build_editor(path)
        if new is None:
            return
        await self.tab_manager.replace_editor(old, new)
        self.tab_manager.update_tab_label(new)
        self._disk_signatures[path] = FileManager.disk_signature(path)
        if isinstance(new, EditorTextArea) and cursor is not None:
            row = min(cursor[0], new.document.line_count - 1)
            new.cursor_location = (row, min(cursor[1], len(new.document.get_line(row))))
        if was_active:
            new.focus()
        self._refresh_status()
        if notify:
            self.notify(f"Reloaded {path.name} (changed on disk)")

    # ==================== Session ====================

    def _session_snapshot(self) -> tuple[list[SessionFile], int]:
        """The named tabs in order (with text cursors) and the index of the active one."""
        files: list[SessionFile] = []
        active = 0
        current = self.tab_manager.get_current_tab_pane()
        for pane in self.tab_manager.panes():
            editor = pane.editor
            if editor is None or editor.file_path is None:
                continue
            if pane is current:
                active = len(files)
            cursor = list(editor.cursor_location) if isinstance(editor, EditorTextArea) else None
            files.append({"path": str(Path(editor.file_path).resolve()), "cursor": cursor})
        return files, active

    def _save_session(self, session: tuple[list[SessionFile], int]) -> None:
        files, active = session
        self.config_manager.set_session(self._root_dir, files, active)

    async def _restore_session(self) -> None:
        """Reopen the tabs saved for the root folder, in order, with their cursors."""
        session = self.config_manager.session_for(self._root_dir)
        if session is None:
            return
        opened: list[Path] = []
        active_path: Path | None = None
        for index, entry in enumerate(session["files"]):
            path = Path(entry["path"])
            if not path.is_file() or self.tab_manager.is_file_open(path):
                continue
            editor = self._build_editor(path)
            if editor is None:
                continue
            await self.tab_manager.add_tab_async(editor, path.name, path)
            self._remember_disk(path)
            opened.append(path)
            if index == session["active"]:
                active_path = path
            cursor = entry["cursor"]
            if isinstance(editor, EditorTextArea) and cursor is not None:
                row = min(cursor[0], editor.document.line_count - 1)
                column = min(cursor[1], len(editor.document.get_line(row)))
                editor.cursor_location = (row, column)
                editor.scroll_cursor_visible()
        target = active_path or (opened[-1] if opened else None)
        if target is not None:
            self.tab_manager.focus_open_file(target)
        self._refresh_status()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        """App shortcuts do nothing while a dialog is open (they are hidden too)."""
        if action in self._APP_SHORTCUT_ACTIONS and isinstance(self.screen, ModalScreen):
            return False
        return True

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

        def on_answer(confirmed: bool | None) -> None:
            if confirmed:
                self._delete_path(target_path, affected)

        self.push_screen(DeleteConfirmModal(target_path, dirty_names=dirty_names), on_answer)

    def _delete_path(self, target_path: Path, affected: list[Path]) -> None:
        """Move a file or directory to the trash, offering permanent deletion if that fails.

        Args:
            target_path: Path to delete
            affected: Open files that are ``target_path`` or inside it
        """
        try:
            FileManager.trash(target_path)
        except OSError as error:

            def on_permanent(confirmed: bool | None) -> None:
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
                    f"Cannot move '{target_path.name}' to trash: {error}. Delete permanently?"
                ),
                on_permanent,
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
        self.refresh_git_status()
        sidebar = self._sidebar

        async def _reload_tree() -> None:
            await sidebar.reload()
            if focus:
                sidebar.focus()

        self.run_worker(_reload_tree())

    # ==================== Status Bar ====================

    def _refresh_status(self) -> None:
        """Show the status of the active tab (empty without tabs)."""
        try:
            status = self.query_one("#status-bar", Static)
        except NoMatches:
            return
        pane = self.tab_manager.get_current_tab_pane()
        if pane is not None and pane.previewing:
            text: str | Text = preview_status("Markdown")
        else:
            text = status_for(self.tab_manager.get_current_content())
        if self._git_branch is not None:
            branch = branch_status(self._git_branch)
            if isinstance(text, Text):
                text = text.copy()
                text.append(f" | {branch}" if text.plain else branch)
            else:
                text = f"{text} | {branch}" if text else branch
        status.update(text)

    def _is_in_active_tab(self, widget: Widget) -> bool:
        """Whether ``widget`` is the active tab's content or inside it."""
        content = self.tab_manager.get_current_content()
        return content is not None and content in widget.ancestors_with_self

    def on_text_area_selection_changed(self, message: TextArea.SelectionChanged) -> None:
        """The cursor or the selection of an editor moved."""
        if self._is_in_active_tab(message.text_area):
            self._refresh_status()
        pane = self._split_pane_of(message.text_area)
        editor = message.text_area
        if pane is not None and isinstance(editor, EditorTextArea):
            self._follow_cursor(pane, editor)

    def on_data_table_cell_highlighted(self, message: DataTable.CellHighlighted) -> None:
        """The cursor of a CSV table moved."""
        if self._is_in_active_tab(message.data_table):
            self._refresh_status()

    def on_csv_grid_header_highlighted(self, message: CsvGrid.HeaderHighlighted) -> None:
        """A CSV table selected a header cell, or left the header."""
        if self._is_in_active_tab(message.grid):
            self._refresh_status()

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        """A view got the focus (e.g. after toggling a CSV between table and text)."""
        bar = self._find_bar()
        if bar is not None and bar.is_open and event.widget is not bar.target:
            if self._is_in_main_tabs(event.widget):
                bar.close()
        if self._is_in_active_tab(event.widget):
            self._refresh_status()

    # ==================== Find / Replace / Go to Line ====================

    def _find_bar(self) -> FindBar | None:
        try:
            return self.query_one("#find-bar", FindBar)
        except NoMatches:
            return None

    def _close_find_bar(self) -> None:
        bar = self._find_bar()
        if bar is not None and bar.is_open:
            bar.close()

    def _is_in_main_tabs(self, widget: Widget) -> bool:
        try:
            tabs = self.query_one("#main-tabs", TabbedContent)
        except NoMatches:
            return False
        return tabs in widget.ancestors_with_self

    def _search_target(self) -> TextArea | None:
        """The text to search in the active tab (None, with a hint, for a CSV table)."""
        if self._active_tab_previewing("search"):
            return None
        content = self.tab_manager.get_current_content()
        if isinstance(content, EditorTextArea):
            return content
        if isinstance(content, CsvEditor):
            if content.current_view == "raw":
                return content.raw_editor
            self.notify("Switch to the text view (Ctrl+T) to search", severity="warning")
        return None

    def _open_find_bar(self, *, replace: bool) -> None:
        target = self._search_target()
        bar = self._find_bar()
        if target is None or bar is None:
            return
        if replace and target.read_only:
            self.notify("This file is read-only", severity="warning")
            return
        bar.open(target, replace=replace)

    def action_find(self) -> None:
        """Open the find bar (Ctrl+F)."""
        self._open_find_bar(replace=False)

    def action_replace(self) -> None:
        """Open the find bar with the replace field (Ctrl+R)."""
        self._open_find_bar(replace=True)

    def action_go_to_line(self) -> None:
        """Ask for a line (or a CSV row) and move the cursor there (Ctrl+G)."""
        if self._active_tab_previewing("go to a line"):
            return
        content = self.tab_manager.get_current_content()
        if isinstance(content, CsvEditor) and content.current_view == "grid":
            grid = content.grid
            if grid is None or grid.row_count == 0:
                return

            def to_row(result: GotoResult | None) -> None:
                if result is not None and grid.is_attached:
                    grid.cursor_coordinate = Coordinate(result[0] - 1, grid.cursor_column)
                    grid.focus()

            self.push_screen(GotoLineModal(grid.row_count, noun="row"), to_row)
            return
        target = (
            content.raw_editor
            if isinstance(content, CsvEditor)
            else content
            if isinstance(content, EditorTextArea)
            else None
        )
        if target is None:
            return
        text_area = target

        def to_line(result: GotoResult | None) -> None:
            if result is None or not text_area.is_attached:
                return
            row = result[0] - 1
            column = (result[1] or 1) - 1
            text_area.cursor_location = (row, min(column, len(text_area.document.get_line(row))))
            text_area.scroll_cursor_visible()
            text_area.focus()

        self.push_screen(GotoLineModal(text_area.document.line_count), to_line)

    # ==================== CSV Delimiter Config ====================

    def _apply_csv_delimiter(self, delimiter: str) -> None:
        """Persist the default CSV delimiter.

        Open CSV files keep their own delimiter; the default only applies to files
        opened later whose delimiter cannot be detected.

        Args:
            delimiter: New default delimiter character
        """
        self.config_manager.csv_delimiter = delimiter


MufoedCliApp._APP_SHORTCUT_ACTIONS = frozenset(
    binding.action for binding in MufoedCliApp.BINDINGS if isinstance(binding, Binding)
)


def _make_tab_select_action(n: int):
    def _action(self) -> None:
        self.tab_manager.select_tab_by_index(n - 1)

    return _action


for _i in range(1, 10):
    setattr(MufoedCliApp, f"action_select_tab_{_i}", _make_tab_select_action(_i))


USAGE = """usage: mufoed-cli [PATH]

Terminal multi-tab notebook editor.

  PATH           folder to browse, or file to open (created if missing)
  -h, --help     show this help and exit
  --version      show the version and exit
"""


def package_version() -> str:
    """Return the installed mufoed-cli version, or "unknown" outside an install."""
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("mufoed-cli")
    except PackageNotFoundError:
        return "unknown"


def main(argv: list[str] | None = None) -> None:
    """Entry point for mufoed-cli."""
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("-h", "--help"):
        print(USAGE, end="")
        return
    if args and args[0] == "--version":
        print(f"mufoed-cli {package_version()}")
        return
    start_path = Path(args[0]) if args else None
    app = MufoedCliApp(start_path=start_path)
    app.run()


if __name__ == "__main__":
    main()
