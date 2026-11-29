"""csv-grid-ux: header editing, visible edits, Backspace, widths and the raw view keyboard."""

from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult
from textual.coordinate import Coordinate
from textual.widgets import Static
from textual.widgets.text_area import Selection

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editors.csv_editor import CsvEditor, CsvGrid, CsvRawEditor
from vg_notebook.ui.status import csv_grid_status

ROWS = [["h1", "h2"], ["aa", "bb"], ["cc", "dd"]]


class _CsvApp(App):
    def __init__(self, rows: list[list[str]] | None = None):
        super().__init__()
        self.editor = CsvEditor([list(r) for r in (rows or ROWS)])

    def compose(self) -> ComposeResult:
        yield self.editor
        yield Static("other", id="other")


def _grid(app: _CsvApp) -> CsvGrid:
    grid = app.editor.grid
    assert grid is not None
    return grid


def _label(grid: CsvGrid, col: int):
    return grid.ordered_columns[col].label


def _status(app: App) -> str:
    return str(app.query_one("#status-bar", Static).render())


# ==================== Header ====================


class TestHeader:
    async def test_rename_a_column(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("home")
            await settle(pilot)
            assert grid.header_column == 0
            assert grid.show_cursor is False
            assert "reverse" in str(_label(grid, 0).style)
            await pilot.press("i", "d")
            await settle(pilot)
            assert _label(grid, 0).plain == "id▏"
            await pilot.press("enter")
            await settle(pilot)
            doc = app.editor.document
            assert doc.header == ["id", "h2"]
            assert doc.data_rows[0] == ["aa", "bb"]
            assert grid.header_column is None
            assert grid.show_cursor is True
            assert grid.cursor_coordinate == Coordinate(0, 0)
            assert _label(grid, 0).plain == "id"
            assert "reverse" not in str(_label(grid, 0).style)

    async def test_ctrl_up_and_change_column(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("ctrl+up", "right")
            await settle(pilot)
            assert grid.header_column == 1
            await pilot.press("f2", "x", "enter")
            await settle(pilot)
            assert app.editor.document.header == ["h1", "h2x"]
            assert grid.cursor_coordinate == Coordinate(0, 1)

    async def test_header_column_stays_in_bounds(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("home", "left", "right", "right", "right")
            await settle(pilot)
            assert grid.header_column == 1

    async def test_escape_and_down_leave_the_header(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("right", "home", "escape")
            await settle(pilot)
            assert grid.header_column is None
            assert grid.cursor_coordinate == Coordinate(0, 1)
            assert app.editor.document.header == ["h1", "h2"]
            await pilot.press("home", "down")
            await settle(pilot)
            assert grid.header_column is None
            assert grid.cursor_coordinate == Coordinate(0, 1)

    async def test_escape_cancels_a_header_edit_first(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("home", "z", "escape")
            await settle(pilot)
            assert app.editor.document.header == ["h1", "h2"]
            assert grid.header_column == 0
            assert _label(grid, 0).plain == "h1"

    async def test_tab_moves_along_the_header(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            # Like cells: Tab starts editing the next header keeping its value.
            await pilot.press("home", "a", "tab", "b", "enter")
            await settle(pilot)
            assert app.editor.document.header == ["a", "h2b"]
            assert grid.header_column is None

    async def test_undo_a_header_change(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press("home", "i", "d", "enter", "ctrl+z")
            await settle(pilot)
            grid = _grid(app)
            assert app.editor.document.header == ["h1", "h2"]
            assert _label(grid, 0).plain == "h1"
            await pilot.press("ctrl+y")
            await settle(pilot)
            assert app.editor.document.header == ["id", "h2"]

    async def test_backspace_empties_the_header_with_undo(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press("home", "backspace")
            await settle(pilot)
            assert app.editor.document.header == ["", "h2"]
            await pilot.press("ctrl+z")
            await settle(pilot)
            assert app.editor.document.header == ["h1", "h2"]

    async def test_header_messages(self):
        seen: list[int | None] = []

        class _Recorder(_CsvApp):
            def on_csv_grid_header_highlighted(self, message: CsvGrid.HeaderHighlighted) -> None:
                seen.append(message.column)

        app = _Recorder()
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press("home", "right", "down")
            await settle(pilot)
            assert seen == [0, 1, None]

    async def test_header_edit_does_not_rebuild_the_table(self, monkeypatch):
        calls: list[int] = []
        original = CsvGrid._load_data
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            monkeypatch.setattr(
                CsvGrid, "_load_data", lambda self: (calls.append(1), original(self))
            )
            await pilot.press("home", "x", "y", "enter")
            await settle(pilot)
            assert calls == []
            assert app.editor.document.header == ["xy", "h2"]


# ==================== Visible cell edit ====================


class TestVisibleEdit:
    async def test_cell_shows_the_buffer_and_a_caret(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("right", "f2", "X")
            await settle(pilot)
            cell = grid.get_cell_at(Coordinate(0, 1))
            assert cell.plain == "bbX▏"
            assert "underline" in str(cell.style)
            await pilot.press("enter")
            await settle(pilot)
            cell = grid.get_cell_at(Coordinate(0, 1))
            assert cell.plain == "bbX"
            assert "underline" not in str(cell.style)
            # The next cell is now being edited (Enter commits and moves down).
            assert grid.get_cell_at(Coordinate(1, 1)).plain == "dd▏"

    async def test_escape_restores_the_plain_cell(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("q", "escape")
            await settle(pilot)
            cell = grid.get_cell_at(Coordinate(0, 0))
            assert cell.plain == "aa"
            assert "underline" not in str(cell.style)


# ==================== Backspace ====================


class TestBackspace:
    async def test_backspace_empties_and_undo_restores(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press("backspace")
            await settle(pilot)
            assert app.editor.document.data_rows[0] == ["", "bb"]
            await pilot.press("ctrl+z")
            await settle(pilot)
            assert app.editor.document.data_rows[0] == ["aa", "bb"]
            assert _grid(app).get_cell_at(Coordinate(0, 0)).plain == "aa"


# ==================== Column widths ====================


class TestWidths:
    async def test_widen_keeps_cursor_and_scroll(self, monkeypatch):
        rows = [["h1", "h2"]] + [[str(i), str(i)] for i in range(100)]
        calls: list[int] = []
        original = CsvGrid._load_data
        app = _CsvApp(rows)
        async with app.run_test(size=(100, 20)) as pilot:
            await settle(pilot)
            grid = _grid(app)
            for _ in range(40):
                await pilot.press("down")
            await pilot.press("right")
            await settle(pilot)
            scroll = grid.scroll_y
            width = grid.virtual_size.width
            assert scroll > 0
            monkeypatch.setattr(
                CsvGrid, "_load_data", lambda self: (calls.append(1), original(self))
            )
            await pilot.press("ctrl+shift+right")
            await settle(pilot)
            assert calls == []
            assert grid.cursor_coordinate == Coordinate(40, 1)
            assert grid.scroll_y == scroll
            assert grid.ordered_columns[1].width == CsvGrid.DEFAULT_COLUMN_WIDTH + 2
            assert grid.virtual_size.width == width + 2
            await pilot.press("ctrl+shift+left", "ctrl+shift+left")
            await settle(pilot)
            assert grid.ordered_columns[1].width == CsvGrid.DEFAULT_COLUMN_WIDTH - 2
            assert grid.virtual_size.width == width - 2
            assert calls == []

    async def test_column_widths_setter_updates_in_place(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            await pilot.press("down")
            grid.column_widths = [5, 9]
            await settle(pilot)
            assert [c.width for c in grid.ordered_columns] == [5, 9]
            assert grid.cursor_coordinate == Coordinate(1, 0)

    async def test_moving_the_cursor_does_not_notify_data_changes(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            grid = _grid(app)
            calls: list[int] = []
            grid._data_change_callback = lambda: calls.append(1)
            await pilot.press("down", "right", "up")
            await settle(pilot)
            assert calls == []


# ==================== Raw view keyboard ====================


class TestRawKeyboard:
    async def _raw(self, pilot, app: _CsvApp) -> CsvRawEditor:
        app.editor.action_toggle_view()
        await settle(pilot, 3)
        raw = app.editor.raw_editor
        assert raw is not None
        return raw

    async def test_alt_shift_right_selects_a_word(self):
        app = _CsvApp([["uno", "dos"], ["a", "b"]])
        async with app.run_test() as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.cursor_location = (0, 0)
            await pilot.press("alt+shift+right")
            await settle(pilot)
            assert raw.selected_text == "uno"

    async def test_tab_inserts_a_tab_and_keeps_focus(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.cursor_location = (1, 0)
            await pilot.press("tab")
            await settle(pilot)
            assert raw.document.get_line(1) == "\taa,bb"
            assert app.focused is raw

    async def test_ctrl_d_duplicates_the_line(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.cursor_location = (1, 0)
            await pilot.press("ctrl+d")
            await settle(pilot)
            assert raw.document.get_line(1) == "aa,bb"
            assert raw.document.get_line(2) == "aa,bb"

    async def test_escape_clears_the_selection(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.selection = Selection((1, 0), (1, 2))
            await pilot.press("escape")
            await settle(pilot)
            assert raw.selected_text == ""
            assert app.focused is raw

    async def test_shift_pagedown_selects(self):
        rows = [["h"]] + [[str(i)] for i in range(100)]
        app = _CsvApp(rows)
        async with app.run_test(size=(60, 20)) as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.cursor_location = (0, 0)
            await pilot.press("shift+pagedown")
            await settle(pilot)
            assert raw.selection.start == (0, 0)
            assert raw.selection.end[0] > 5

    async def test_no_auto_pairs(self):
        app = _CsvApp()
        async with app.run_test() as pilot:
            await settle(pilot)
            raw = await self._raw(pilot, app)
            raw.cursor_location = (1, 0)
            await pilot.press('"')
            await settle(pilot)
            assert raw.document.get_line(1) == '"aa,bb'


# ==================== Status bar ====================


class TestHeaderStatus:
    def test_csv_grid_status_header(self):
        assert (
            csv_grid_status(2, 0, ["h1", "h2"], header=True).plain == "Rows: 2 | Header | h1 | h2"
        )

    async def test_status_bar_with_the_header_selected(self, tmp_path: Path):
        path = tmp_path / "b.csv"
        path.write_text("h1,h2\naa,bb\ncc,dd\n")
        app = VgNotebookApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("home")
            await settle(pilot)
            assert _status(app) == "Rows: 2 | Header | h1 | h2"
            await pilot.press("down")
            await settle(pilot)
            assert _status(app) == "Rows: 2 | Row: 1 | aa | bb"


def test_text_keys_does_not_import_app_widgets():
    import ast

    import vg_notebook.editing.text_keys as text_keys

    source = Path(text_keys.__file__).read_text(encoding="utf-8")
    imported = [
        node.module
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module
    ]
    forbidden = ("vg_notebook.app", "vg_notebook.editor", "vg_notebook.editors", "vg_notebook.ui")
    assert not [m for m in imported if m.startswith(forbidden)]


def test_both_text_views_share_the_keyboard():
    from vg_notebook.editing.text_keys import KeyboardTextArea
    from vg_notebook.editor import EditorTextArea

    assert issubclass(EditorTextArea, KeyboardTextArea)
    assert issubclass(CsvRawEditor, KeyboardTextArea)
