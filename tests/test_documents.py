"""Editors and the sidebar work in a bare App and talk through messages.

openspec change document-model-and-messages.
"""

from __future__ import annotations

import ast
from pathlib import Path

from textual.app import App, ComposeResult
from textual.widget import Widget

from conftest import REPO_ROOT
from vg_notebook.documents import (
    CloseRequested,
    ColumnWidthsChanged,
    DocumentStateChanged,
    EditableDocument,
)
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.editors.csv_editor import CsvEditor, CsvRawEditor
from vg_notebook.ui.widgets import AsciiDirectoryTree


class _Recorder(App):
    """Minimal host that records every message it receives from its child."""

    def __init__(self, child: Widget) -> None:
        super().__init__()
        self.child = child
        self.received: list[object] = []

    def compose(self) -> ComposeResult:
        yield self.child

    def on_document_state_changed(self, message: DocumentStateChanged) -> None:
        self.received.append(message)

    def on_close_requested(self, message: CloseRequested) -> None:
        self.received.append(message)

    def on_column_widths_changed(self, message: ColumnWidthsChanged) -> None:
        self.received.append(message)

    def on_ascii_directory_tree_delete_requested(
        self, message: AsciiDirectoryTree.DeleteRequested
    ) -> None:
        self.received.append(message)

    def on_ascii_directory_tree_width_changed(
        self, message: AsciiDirectoryTree.WidthChanged
    ) -> None:
        self.received.append(message)

    def of_type(self, kind: type) -> list:
        return [m for m in self.received if isinstance(m, kind)]


async def _settle(pilot, times: int = 2) -> None:
    for _ in range(times):
        await pilot.pause()


def test_both_editors_satisfy_the_contract():
    assert isinstance(EditorTextArea("x"), EditableDocument)
    assert isinstance(CsvEditor(initial_data=[["a"]]), EditableDocument)


def test_display_names(tmp_path: Path):
    assert EditorTextArea("", untitled_name="untitled-3").display_name == "untitled-3"
    assert EditorTextArea("", file_path=tmp_path / "a.md").display_name == "a.md"
    assert CsvEditor(file_path=tmp_path / "d.csv").display_name == "d.csv"


async def test_text_editor_posts_state_and_close():
    editor = EditorTextArea("hola")
    app = _Recorder(editor)
    async with app.run_test() as pilot:
        editor.focus()
        await pilot.press("x")
        await _settle(pilot)
        states = app.of_type(DocumentStateChanged)
        assert states and states[-1].document is editor and editor.dirty
        await pilot.press("ctrl+w")
        await _settle(pilot)
        assert len(app.of_type(CloseRequested)) == 1


async def test_csv_raw_view_posts_close():
    editor = CsvEditor(initial_data=[["a"], ["1"]])
    app = _Recorder(editor)
    async with app.run_test() as pilot:
        await _settle(pilot)
        editor.action_toggle_view()
        await _settle(pilot)
        assert isinstance(app.focused, CsvRawEditor)
        await pilot.press("ctrl+w")
        await _settle(pilot)
        assert len(app.of_type(CloseRequested)) == 1


async def test_csv_editor_posts_state_and_widths(tmp_path: Path):
    path = tmp_path / "d.csv"
    editor = CsvEditor(
        document=CsvDocument.from_text("a,b\n1,2\n", default_delimiter=","), file_path=path
    )
    app = _Recorder(editor)
    async with app.run_test() as pilot:
        await _settle(pilot)
        await pilot.press("9", "enter")
        await _settle(pilot)
        assert app.of_type(DocumentStateChanged)[-1].document is editor
        await pilot.press("escape", "ctrl+shift+right")
        await _settle(pilot)
        widths = app.of_type(ColumnWidthsChanged)
        assert widths and widths[-1].file_path == path.resolve()
        assert widths[-1].widths[0] == 18


async def test_saved_as_updates_text_editor(tmp_path: Path):
    editor = EditorTextArea("print(1)", untitled_name="untitled-1")
    app = _Recorder(editor)
    async with app.run_test() as pilot:
        editor.cursor_location = (0, 3)
        editor.saved_as(tmp_path / "s.py")
        await _settle(pilot)
        assert editor.file_path == tmp_path / "s.py"
        assert editor.language == "python"
        assert editor.cursor_location == (0, 3)
        assert not editor.dirty
        assert app.of_type(DocumentStateChanged)


def test_file_manager_does_not_import_widgets():
    source = (REPO_ROOT / "src/vg_notebook/managers/file_manager.py").read_text(encoding="utf-8")
    imported: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
        elif isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
    forbidden = ("vg_notebook.editor", "vg_notebook.editors.csv_editor", "vg_notebook.ui")
    assert not [m for m in imported if m == forbidden[0] or m.startswith(forbidden[1:])]


async def test_sidebar_applies_initial_width(tmp_path: Path):
    tree = AsciiDirectoryTree(tmp_path, width=33)
    app = _Recorder(tree)
    async with app.run_test(size=(120, 30)) as pilot:
        await _settle(pilot)
        assert tree.size.width == 33


async def test_sidebar_delete_key_posts_delete_requested(tmp_path: Path):
    (tmp_path / "solo.md").write_text("s", encoding="utf-8")
    tree = AsciiDirectoryTree(tmp_path)
    app = _Recorder(tree)
    async with app.run_test() as pilot:
        tree.focus()
        await _settle(pilot, 4)
        await pilot.press("down", "delete")
        await _settle(pilot)
        requests = app.of_type(AsciiDirectoryTree.DeleteRequested)
        assert [r.path.name for r in requests] == ["solo.md"]


async def test_sidebar_resize_posts_width_changed(tmp_path: Path):
    tree = AsciiDirectoryTree(tmp_path, width=30)
    app = _Recorder(tree)
    async with app.run_test(size=(120, 30)) as pilot:
        await _settle(pilot)
        await pilot.mouse_down(tree, offset=(29, 2))
        await pilot.hover(tree, offset=(39, 2))
        await pilot.mouse_up(tree, offset=(39, 2))
        await _settle(pilot)
        changes = app.of_type(AsciiDirectoryTree.WidthChanged)
        assert changes and changes[-1].width == 40


async def test_settings_command_opens_settings(tmp_path: Path):
    from vg_notebook.app import VgNotebookApp
    from vg_notebook.ui.commands import SettingsCommandProvider
    from vg_notebook.ui.modals import SettingsModal

    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        provider = SettingsCommandProvider(app.screen)
        provider._open_settings()
        await _settle(pilot, 3)
        assert isinstance(app.screen, SettingsModal)


async def test_ctrl_w_in_editor_closes_exactly_one_tab(tmp_path: Path):
    from textual.widgets import TabbedContent

    from vg_notebook.app import VgNotebookApp

    a, b = tmp_path / "a.md", tmp_path / "b.md"
    a.write_text("a", encoding="utf-8")
    b.write_text("b", encoding="utf-8")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        for path in (a, b):
            app._open_file_in_tab(path)
            await _settle(pilot)
        assert isinstance(app.focused, EditorTextArea)
        await pilot.press("ctrl+w")
        await _settle(pilot, 3)
        tabs = app.query_one("#main-tabs", TabbedContent)
        assert [str(t.label) for t in tabs.query("ContentTab")] == ["a.md"]
