"""editor-keyboard-ux: Escape, Shift+PgUp/PgDn selection and the status bar."""

from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.widgets import Static
from textual.widgets.text_area import Selection

from conftest import answer_filename, settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editing.languages import PLAIN_TEXT, REGISTRY, support_for_language
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor, CsvGrid, CsvRawEditor
from vg_notebook.ui.modals import FilenamePromptModal
from vg_notebook.ui.status import csv_grid_status, status_for, text_status

LINES_200 = "\n".join(f"line {i}" for i in range(200)) + "\n"


class _Harness(App):
    def __init__(self, editor: EditorTextArea):
        super().__init__()
        self._editor = editor

    def compose(self) -> ComposeResult:
        yield self._editor
        yield EditorTextArea("other", file_path=None)

    def on_mount(self) -> None:
        self._editor.focus()


def _status(app: App) -> str:
    return str(app.query_one("#status-bar", Static).render())


# ==================== Escape ====================


class TestEscape:
    async def test_escape_with_selection_clears_it_and_keeps_focus(self):
        editor = EditorTextArea("hola mundo")
        app = _Harness(editor)
        async with app.run_test() as pilot:
            editor.selection = Selection((0, 0), (0, 4))
            await pilot.press("escape")
            await settle(pilot)
            assert editor.selection == Selection.cursor((0, 4))
            assert editor.selected_text == ""
            assert app.focused is editor

    async def test_escape_keeps_the_active_end_of_a_backwards_selection(self):
        editor = EditorTextArea("hola mundo")
        app = _Harness(editor)
        async with app.run_test() as pilot:
            editor.selection = Selection((0, 4), (0, 0))
            await pilot.press("escape")
            await settle(pilot)
            assert editor.selection == Selection.cursor((0, 0))

    async def test_escape_without_selection_changes_nothing(self):
        editor = EditorTextArea("hola mundo")
        app = _Harness(editor)
        async with app.run_test() as pilot:
            editor.cursor_location = (0, 3)
            await pilot.press("escape")
            await settle(pilot)
            assert editor.text == "hola mundo"
            assert editor.selection == Selection.cursor((0, 3))
            assert app.focused is editor

    async def test_escape_in_read_only_editor_keeps_focus(self):
        editor = EditorTextArea("hola mundo")
        editor.read_only = True
        app = _Harness(editor)
        async with app.run_test() as pilot:
            editor.selection = Selection((0, 0), (0, 4))
            await pilot.press("escape")
            await settle(pilot)
            assert editor.selected_text == ""
            assert app.focused is editor

    async def test_escape_still_cancels_a_dialog_over_the_editor(self, tmp_path: Path):
        path = tmp_path / "a.md"
        path.write_text("hola\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            await app.run_action("save_as")
            await settle(pilot, 3)
            assert isinstance(app.screen, FilenamePromptModal)
            await pilot.press("escape")
            await settle(pilot, 3)
            assert not isinstance(app.screen, FilenamePromptModal)
            assert app.tab_manager.get_current_content() is editor


# ==================== Page selection ====================


class TestPageSelection:
    async def test_shift_pagedown_then_pageup_select_by_pages(self):
        editor = EditorTextArea(LINES_200)
        app = _Harness(editor)
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("shift+pagedown")
            await settle(pilot)
            start, end = editor.selection
            assert start == (0, 0)
            assert end[0] > 5
            first_end = end
            await pilot.press("shift+pagedown")
            await settle(pilot)
            assert editor.selection.start == (0, 0)
            assert editor.selection.end[0] > first_end[0]
            await pilot.press("shift+pageup")
            await settle(pilot)
            assert editor.selection.start == (0, 0)
            assert editor.selection.end == first_end

    async def test_pagedown_and_pageup_without_shift_only_move(self):
        editor = EditorTextArea(LINES_200)
        app = _Harness(editor)
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("pagedown")
            await settle(pilot)
            after_down = editor.selection
            assert after_down.start == after_down.end
            assert after_down.end[0] > 5
            # Textual moves by the visible height: the same as the select variant.
            height = editor.content_size.height
            assert after_down.end[0] == height
            await pilot.press("pageup")
            await settle(pilot)
            assert editor.selection == Selection.cursor((0, 0))


# ==================== Language labels ====================


class TestLanguageLabels:
    def test_every_language_has_a_label(self):
        for support in (*REGISTRY, PLAIN_TEXT):
            assert support.label, support.name

    def test_labels(self):
        expected = {
            "env": "Env",
            "markdown": "Markdown",
            "json": "JSON",
            "python": "Python",
            "toml": "TOML",
            "yaml": "YAML",
            "html": "HTML",
            "css": "CSS",
            "javascript": "JavaScript",
            "typescript": "TypeScript",
            "bash": "Shell",
            "sql": "SQL",
        }
        assert {s.name: s.label for s in REGISTRY} == expected
        assert PLAIN_TEXT.label == "Plain text"
        assert support_for_language(None).label == "Plain text"


# ==================== Status text (pure) ====================


class TestStatusText:
    def test_text_status(self):
        assert text_status(12, 5, "Markdown", 0) == "Ln 12, Col 5 | Markdown"

    def test_text_status_with_selection(self):
        assert text_status(1, 5, "Plain text", 4) == "Ln 1, Col 5 | Plain text | 4 selected"

    def test_csv_grid_status(self):
        status = csv_grid_status(50, 4, ["3", "3"])
        assert isinstance(status, Text)
        assert status.plain == "Rows: 50 | Row: 4 | 3 | 3"

    def test_csv_grid_status_truncates_preview(self):
        values = ["x" * 20, "y" * 20, "a", "b", "c", "d"]
        status = csv_grid_status(2, 1, values)
        assert status.plain == "Rows: 2 | Row: 1 | " + ("x" * 20 + " | " + "y" * 20)[:30] + "..."

    def test_csv_grid_status_empty(self):
        assert csv_grid_status(0, 0, []).plain == "Rows: 0 | Row: 0"

    def test_csv_grid_status_markup_is_literal(self):
        assert csv_grid_status(1, 1, ["[bold]x"]).plain == "Rows: 1 | Row: 1 | [bold]x"

    def test_status_for_nothing(self):
        assert status_for(None) == ""

    async def test_status_for_widgets_in_a_bare_app(self):
        editor = EditorTextArea("abc\ndef", language="markdown")
        app = _Harness(editor)
        async with app.run_test() as pilot:
            editor.selection = Selection((1, 0), (1, 2))
            await settle(pilot)
            assert status_for(editor) == "Ln 2, Col 3 | Markdown | 2 selected"


# ==================== Status bar in the app ====================


class TestStatusBar:
    async def test_text_file_follows_the_cursor(self, tmp_path: Path):
        path = tmp_path / "notas.md"
        path.write_text(LINES_200)
        app = VgNotebookApp(start_path=path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | Markdown"
            await pilot.press("down", "down", "right")
            await settle(pilot)
            assert _status(app) == "Ln 3, Col 2 | Markdown"
            await pilot.press("shift+right", "shift+right")
            await settle(pilot)
            assert _status(app) == "Ln 3, Col 4 | Markdown | 2 selected"

    async def test_plain_text_label(self, tmp_path: Path):
        path = tmp_path / "a.txt"
        path.write_text("hola\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | Plain text"

    async def test_typing_updates_the_status(self, tmp_path: Path):
        path = tmp_path / "a.txt"
        path.write_text("")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("x", "y")
            await settle(pilot)
            assert _status(app) == "Ln 1, Col 3 | Plain text"

    async def test_csv_grid_follows_the_cursor(self, tmp_path: Path):
        path = tmp_path / "b.csv"
        path.write_text("h1,h2\n" + "\n".join(f"{i},{i}" for i in range(50)) + "\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            assert _status(app) == "Rows: 50 | Row: 1 | 0 | 0"
            await pilot.press("down", "down", "down")
            await settle(pilot)
            assert _status(app) == "Rows: 50 | Row: 4 | 3 | 3"

    async def test_csv_raw_view(self, tmp_path: Path):
        path = tmp_path / "b.csv"
        path.write_text("h1,h2\n1,2\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+comma")
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | CSV"
            await pilot.press("down", "right")
            await settle(pilot)
            assert _status(app) == "Ln 2, Col 2 | CSV"
            await pilot.press("ctrl+comma")
            await settle(pilot, 3)
            assert _status(app) == "Rows: 1 | Row: 1 | 1 | 2"

    async def test_tab_switch_and_closing_the_last_tab(self, tmp_path: Path):
        csv_path = tmp_path / "b.csv"
        csv_path.write_text("h1,h2\n1,2\n")
        md_path = tmp_path / "notas.md"
        md_path.write_text("hola\n")
        app = VgNotebookApp(start_path=csv_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            assert _status(app).startswith("Rows: 1 | Row: 1")
            app._open_file_in_tab(md_path)
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | Markdown"
            await pilot.press("ctrl+pageup")
            await settle(pilot, 3)
            assert _status(app).startswith("Rows: 1 | Row: 1")
            await pilot.press("ctrl+w")
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | Markdown"
            await pilot.press("ctrl+w")
            await settle(pilot, 3)
            assert app.tab_manager.get_current_content() is None
            assert _status(app) == ""

    async def test_background_tab_does_not_overwrite_the_status(self, tmp_path: Path):
        a = tmp_path / "a.md"
        a.write_text("uno\ndos\n")
        b = tmp_path / "b.txt"
        b.write_text("tres\n")
        app = VgNotebookApp(start_path=a)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            first = app.tab_manager.get_current_content()
            assert isinstance(first, EditorTextArea)
            app._open_file_in_tab(b)
            await settle(pilot, 3)
            first.cursor_location = (1, 2)
            await settle(pilot)
            assert _status(app) == "Ln 1, Col 1 | Plain text"

    async def test_save_as_changes_the_language(self, tmp_path: Path):
        path = tmp_path / "a.txt"
        path.write_text("{}\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | Plain text"

            await app.run_action("save_as")
            await settle(pilot, 3)
            await answer_filename(pilot, str(tmp_path / "a.json"))
            await settle(pilot, 3)
            assert _status(app) == "Ln 1, Col 1 | JSON"


# ==================== CsvEditor public views ====================


class TestCsvEditorViews:
    async def test_public_view_properties(self):
        editor = CsvEditor([["h"], ["1"]])

        class _App(App):
            def compose(self) -> ComposeResult:
                yield editor

        app = _App()
        async with app.run_test() as pilot:
            await settle(pilot)
            assert editor.current_view == "grid"
            assert isinstance(editor.grid, CsvGrid)
            assert editor.raw_editor is None
            editor.action_toggle_view()
            await settle(pilot, 3)
            assert editor.current_view == "raw"
            assert editor.grid is None
            assert isinstance(editor.raw_editor, CsvRawEditor)
