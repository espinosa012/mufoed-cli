"""Scenario tests for openspec change csv-data-integrity.

Each test names the spec requirement / scenario it covers
(openspec/changes/csv-data-integrity/specs/...).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from textual.app import App, ComposeResult
from textual.coordinate import Coordinate
from textual.widgets import Input, TabbedContent

from vg_notebook.app import VgNotebookApp
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.editors.csv_editor import CsvEditor, CsvGrid, CsvRawEditor
from vg_notebook.ui.modals import SettingsModal

# ----------------------------------------------------------------- helpers


class _Harness(App):
    def __init__(self, editor: CsvEditor) -> None:
        super().__init__()
        self.editor = editor

    def compose(self) -> ComposeResult:
        yield self.editor


def _editor(text: str, *, default: str = ",", suffix: str = ".csv") -> CsvEditor:
    return CsvEditor(document=CsvDocument.from_text(text, default_delimiter=default, suffix=suffix))


def _labels(grid: CsvGrid) -> list[str]:
    return [str(column.label) for column in grid.ordered_columns]


def _tab_labels(app: App) -> list[str]:
    tabs = app.query_one("#main-tabs", TabbedContent)
    return [str(tab.label) for tab in tabs.query("ContentTab")]


async def _open(app: VgNotebookApp, pilot, path: Path) -> CsvEditor:
    app._open_file_in_tab(path)
    await pilot.pause()
    await pilot.pause()
    return app.query_one(CsvEditor)


async def _toggle(editor: CsvEditor, pilot) -> None:
    editor.action_toggle_view()
    await pilot.pause()
    await pilot.pause()


# ------------------------------------------------------------- widget level


class TestFilasIrregulares:
    async def test_longer_row_than_header(self):
        editor = _editor("a,b\n1,2,3\n")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            grid = editor._grid
            assert grid is not None
            assert _labels(grid) == ["a", "b", ""]
            assert grid.get_row_values(0) == ["1", "2", "3"]

    async def test_short_row_kept_when_editing_another(self):
        editor = _editor("a,b,c\n1\n4,5,6\n")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            grid = editor._grid
            assert grid is not None
            grid.cursor_coordinate = Coordinate(1, 2)
            await pilot.press("7", "enter")
            await pilot.pause()
            assert editor.to_csv_text() == "a,b,c\n1\n4,5,7\n"

    async def test_editing_missing_cell_extends_row(self):
        editor = _editor("a,b,c\n1\n4,5,6\n")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            grid = editor._grid
            assert grid is not None
            grid.cursor_coordinate = Coordinate(0, 2)
            await pilot.press("x", "enter")
            await pilot.pause()
            assert editor.to_csv_text() == "a,b,c\n1,,x\n4,5,6\n"


class TestSoloCabecera:
    async def test_open_header_only(self):
        editor = _editor("a,b,c")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            grid = editor._grid
            assert grid is not None
            assert _labels(grid) == ["a", "b", "c"]
            assert grid.row_count == 0
            assert editor.dirty is False

    async def test_add_first_row(self):
        editor = _editor("a,b,c")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            await pilot.press("alt+enter")
            await pilot.pause()
            grid = editor._grid
            assert grid is not None
            assert grid.row_count == 1
            await pilot.press("1", "enter")
            await pilot.pause()
            assert editor.to_csv_text() == "a,b,c\n1,,"

    async def test_undo_first_row_insertion(self):
        editor = _editor("a,b,c")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            await pilot.press("alt+enter")
            await pilot.pause()
            await pilot.press("ctrl+z")
            await pilot.pause()
            assert editor.to_csv_text() == "a,b,c"
            assert editor.dirty is False


class TestVistaDeTexto:
    async def test_unclosed_quote_survives_toggle(self):
        editor = _editor("")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            await _toggle(editor, pilot)
            raw = editor._raw_editor
            assert isinstance(raw, CsvRawEditor)
            raw.insert('a,"b')
            await pilot.pause()
            await _toggle(editor, pilot)
            await _toggle(editor, pilot)
            raw = editor._raw_editor
            assert raw is not None
            assert raw.text == 'a,"b'
            assert editor.to_csv_text() == 'a,"b'

    async def test_fill_empty_csv_from_raw_view(self):
        editor = _editor("")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            assert editor._grid is not None and editor._grid.ordered_columns == []
            await _toggle(editor, pilot)
            raw = editor._raw_editor
            assert raw is not None
            raw.insert("x,y\n1,2")
            await pilot.pause()
            await _toggle(editor, pilot)
            grid = editor._grid
            assert grid is not None
            assert _labels(grid) == ["x", "y"]
            assert grid.get_row_values(0) == ["1", "2"]

    async def test_format_only_change_marks_dirty_and_saves_verbatim(self):
        editor = _editor("a,b\n")
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            await _toggle(editor, pilot)
            raw = editor._raw_editor
            assert raw is not None
            raw.replace('"a",b\n', (0, 0), (1, 0))
            await pilot.pause()
            assert editor.dirty is True
            assert editor.to_csv_text() == '"a",b\n'

    async def test_untouched_raw_view_keeps_mixed_newlines(self):
        # TextArea normalizes newlines when loading; leaving it untouched must not.
        text = 'x,"1\n2"\r\ny\r\n'
        editor = _editor(text)
        async with _Harness(editor).run_test() as pilot:
            await pilot.pause()
            await _toggle(editor, pilot)
            await _toggle(editor, pilot)
            assert editor.to_csv_text() == text
            assert editor.dirty is False


# ---------------------------------------------------------------- app level


@pytest.fixture
def files(tmp_path: Path) -> Path:
    folder = tmp_path / "data"
    folder.mkdir()
    return folder


class TestApertura:
    async def test_open_csv(self, files: Path):
        path = files / "datos.csv"
        path.write_text("a,b\n1,2\n", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            grid = editor._grid
            assert grid is not None
            assert app.focused is grid
            assert _labels(grid) == ["a", "b"]
            assert grid.get_row_values(0) == ["1", "2"]
            assert grid.cursor_coordinate == Coordinate(0, 0)

    async def test_open_tsv(self, files: Path):
        path = files / "datos.tsv"
        path.write_text("a,b\tc\n1,2\t3\n", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            assert editor.delimiter == "\t"
            assert editor.header == ["a,b", "c"]

    async def test_semicolon_detected_with_comma_default(self, files: Path):
        path = files / "datos.csv"
        path.write_text("a;b\n1;2\n", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            assert app.config_manager.csv_delimiter == ","
            editor = await _open(app, pilot, path)
            assert editor.header == ["a", "b"]

    async def test_empty_csv_opens(self, files: Path):
        path = files / "vacio.csv"
        path.write_text("", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            assert editor._grid is not None and editor._grid.ordered_columns == []
            assert _tab_labels(app) == ["vacio.csv"]

    async def test_open_and_toggle_does_not_mark_dirty(self, files: Path):
        path = files / "datos.csv"
        path.write_bytes(b'a,b,c\r\n1\r\n"x, y",2,3,4\r\n')
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            await pilot.press("ctrl+comma")
            await pilot.pause()
            await pilot.press("ctrl+comma")
            await pilot.pause()
            assert editor.dirty is False
            assert _tab_labels(app) == ["datos.csv"]


class TestDelimitadorPropio:
    async def test_changing_default_does_not_touch_open_file(self, files: Path):
        path = files / "datos.csv"
        path.write_text("a;b\n1;2\n", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            app._apply_csv_delimiter(",")
            await pilot.pause()
            assert app.config_manager.csv_delimiter == ","
            assert editor.header == ["a", "b"]
            await pilot.press("9", "escape")  # edit started, then cancelled
            await pilot.press("9", "enter")
            await pilot.pause()
            await pilot.press("ctrl+s")
            await pilot.pause()
        assert path.read_text(encoding="utf-8") == "a;b\n9;2\n"


class TestGuardado:
    async def _edit_first_cell_and_save(self, app, pilot, path: Path, value: str) -> CsvEditor:
        editor = await _open(app, pilot, path)
        await pilot.press(*value, "enter")
        await pilot.pause()
        await pilot.press("ctrl+s")
        await pilot.pause()
        return editor

    async def test_delimiter_inside_value(self, files: Path):
        path = files / "p.csv"
        path.write_text('id,nombre\n1,"Pérez, Ana"\n', encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            await self._edit_first_cell_and_save(app, pilot, path, "2")
        assert path.read_text(encoding="utf-8") == 'id,nombre\n2,"Pérez, Ana"\n'
        reopened = CsvDocument.from_text(path.read_text(encoding="utf-8"), default_delimiter=",")
        assert reopened.data_rows == [["2", "Pérez, Ana"]]

    async def test_quotes_inside_value(self, files: Path):
        path = files / "q.csv"
        path.write_text("a\nx\n", encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            editor.document.set_cell(1, 0, 'dijo "hola"')
            await pilot.press("ctrl+s")
            await pilot.pause()
        assert path.read_text(encoding="utf-8") == 'a\n"dijo ""hola"""\n'

    async def test_multiline_field(self, files: Path):
        path = files / "m.csv"
        path.write_text('a,b\n1,"línea 1\nlínea 2"\n', encoding="utf-8")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            assert editor.data == [["1", "línea 1\nlínea 2"]]
            assert editor._grid is not None and editor._grid.row_count == 1

    async def test_save_without_edits_is_byte_identical(self, files: Path):
        original = b'"a","b"\r\n"1","2"\r\n'
        path = files / "s.csv"
        path.write_bytes(original)
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            await _open(app, pilot, path)
            await pilot.press("ctrl+s")
            await pilot.pause()
        assert path.read_bytes() == original

    async def test_edit_then_undo_is_byte_identical(self, files: Path):
        original = b'"a","b"\r\n"1","2"\r\n'
        path = files / "u.csv"
        path.write_bytes(original)
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            editor = await _open(app, pilot, path)
            await pilot.press("9", "enter")
            await pilot.pause()
            assert editor.dirty is True
            await pilot.press("ctrl+z")  # cancels the edit started by Enter
            await pilot.press("ctrl+z")  # undoes the committed change
            await pilot.pause()
            await pilot.press("ctrl+s")
            await pilot.pause()
        assert path.read_bytes() == original

    async def test_crlf_file_edited_keeps_crlf(self, files: Path):
        path = files / "c.csv"
        path.write_bytes(b"a,b\r\n1,2\r\n")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            await self._edit_first_cell_and_save(app, pilot, path, "9")
        assert path.read_bytes() == b"a,b\r\n9,2\r\n"

    async def test_no_trailing_newline_is_kept(self, files: Path):
        path = files / "n.csv"
        path.write_bytes(b"a,b\n1,2")
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            await self._edit_first_cell_and_save(app, pilot, path, "9")
        assert path.read_bytes() == b"a,b\n9,2"


class TestAjustesTabulador:
    async def test_tab_escape_is_saved_and_shown(self, files: Path):
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            app.action_open_settings()
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, SettingsModal)
            from conftest import answer_settings

            await answer_settings(pilot, "\\t")
            assert not isinstance(app.screen, SettingsModal)
            assert app.config_manager.csv_delimiter == "\t"
            app.action_open_settings()
            await pilot.pause()
            assert app.screen.query_one("#csv-delimiter", Input).value == "\\t"

    async def test_too_long_delimiter_still_rejected(self, files: Path):
        app = VgNotebookApp(start_path=files)
        async with app.run_test() as pilot:
            app.action_open_settings()
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, SettingsModal)
            from conftest import answer_settings

            await answer_settings(pilot, ";;")
            assert isinstance(app.screen, SettingsModal)
            assert app.config_manager.csv_delimiter == ","
