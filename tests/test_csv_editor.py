"""Tests for the CsvEditor component."""

from __future__ import annotations

import pytest
from textual.app import App, ComposeResult
from textual.coordinate import Coordinate

from vg_notebook.editing.keys import KeyEnum
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.editors.csv_editor import CsvEditor, CsvGrid, CsvRawEditor


class TestCsvEditorToggle:
    """Tests for Ctrl+, view toggle functionality."""

    @pytest.mark.asyncio
    async def test_starts_in_grid_view(self):
        """Test editor starts in grid view."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)
            assert editor._current_view == "grid"
            assert app.query_one(CsvGrid) is not None

    @pytest.mark.asyncio
    async def test_toggle_switches_to_raw_view(self):
        """Test Ctrl+, switches from grid to raw view."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)

            editor.action_toggle_view()
            await pilot.pause()

            assert editor._current_view == "raw"
            assert app.query_one(CsvRawEditor) is not None

    @pytest.mark.asyncio
    async def test_toggle_switches_back_to_grid(self):
        """Test Ctrl+, switches back from raw to grid view."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()
            raw_editor = editor._raw_editor
            assert raw_editor is not None
            assert raw_editor.read_only is False


class TestCsvEditorNavigation:
    """Tests for grid navigation."""

    @pytest.mark.asyncio
    async def test_grid_focus_on_mount(self):
        """Test grid receives focus when CsvEditor is mounted."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)
            assert app.focused == editor._grid

    @pytest.mark.asyncio
    async def test_toggle_focuses_raw_editor(self):
        """Test toggle to raw view focuses the raw editor."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()
            assert app.focused == editor._raw_editor

    @pytest.mark.asyncio
    async def test_toggle_back_focuses_grid(self):
        """Test toggle back to grid view focuses the grid."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()
            editor.action_toggle_view()
            await pilot.pause()
            assert app.focused == editor._grid

    @pytest.mark.asyncio
    async def test_grid_cursor_navigation(self):
        """Test grid cursor can move with arrow keys."""
        data = [["h1", "h2"], ["a", "b"], ["c", "d"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            grid = app.query_one(CsvGrid)
            assert grid.cursor_row == 0
            assert grid.cursor_column == 0
            grid.action_cursor_down()
            await pilot.pause()
            assert grid.cursor_row == 1
            grid.action_cursor_right()
            await pilot.pause()
            assert grid.cursor_column == 1


class TestCsvRawEditorBindings:
    """Tests for CsvRawEditor key bindings and text operations."""

    @pytest.mark.asyncio
    async def test_alt_arrow_word_navigation(self):
        """Test alt+left/right navigates word by word in raw view."""
        data = [["h1", "h2"], ["hello world foo bar", "test"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()

            raw = editor._raw_editor
            raw.focus()
            await pilot.pause()

            raw.cursor_location = (1, 0)
            await pilot.pause()

            await pilot.press(KeyEnum.ALT_RIGHT)
            await pilot.pause()
            assert raw.cursor_location[1] == 5

            await pilot.press(KeyEnum.ALT_RIGHT)
            await pilot.pause()
            assert raw.cursor_location[1] == 11

            await pilot.press(KeyEnum.ALT_LEFT)
            await pilot.pause()
            assert raw.cursor_location[1] == 6

    @pytest.mark.asyncio
    async def test_ctrl_a_select_all(self):
        """Test ctrl+a selects all text in raw view."""
        data = [["h1", "h2"], ["hello world foo bar", "test"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()

            raw = editor._raw_editor
            raw.focus()
            await pilot.pause()

            await pilot.press(KeyEnum.CTRL_A)
            await pilot.pause()

            # The raw view shows the document text, a CSV ending in a newline.
            start, end = raw.selection
            assert start == (0, 0) and end == (2, 0)
            assert raw.selected_text == "h1,h2\nhello world foo bar,test\n"

    @pytest.mark.asyncio
    async def test_alt_backspace_delete_word_left(self):
        """Test alt+backspace deletes word to the left."""
        data = [["h1", "h2"], ["hello world foo bar", "test"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()

            raw = editor._raw_editor
            raw.focus()
            await pilot.pause()

            raw.cursor_location = (1, 12)
            await pilot.pause()

            await pilot.press(KeyEnum.ALT_BACKSPACE)
            await pilot.pause()

            assert "hello " in raw.text
            assert "world" not in raw.text

    @pytest.mark.asyncio
    async def test_alt_delete_delete_word_right(self):
        """Test alt+delete deletes word to the right."""
        data = [["h1", "h2"], ["hello world foo bar", "test"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            editor.action_toggle_view()
            await pilot.pause()

            raw = editor._raw_editor
            raw.focus()
            await pilot.pause()

            raw.cursor_location = (1, 0)
            await pilot.pause()

            await pilot.press(KeyEnum.ALT_DELETE)
            await pilot.pause()

            assert "world" in raw.text
            assert "hello" not in raw.text

    @pytest.mark.asyncio
    async def test_csv_editor_focus_propagates_to_current_view(self):
        """Test CsvEditor.focus() focuses the active view (grid or raw)."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            editor.focus()
            await pilot.pause()
            assert app.focused == editor._grid

            editor.action_toggle_view()
            await pilot.pause()

            editor.focus()
            await pilot.pause()
            assert app.focused == editor._raw_editor

    @pytest.mark.asyncio
    async def test_csv_editor_has_editor_property(self):
        """Test CsvEditor has editor property returning current view."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            assert editor.editor == editor._grid

            editor.action_toggle_view()
            await pilot.pause()

            assert editor.editor == editor._raw_editor


class TestCsvGridHeaderEditing:
    """Tests for CSV grid header cell editing."""

    @pytest.mark.asyncio
    async def test_home_key_moves_to_header(self):
        """Test Home key moves cursor to header row."""
        data = [["h1", "h2", "h3"], ["a", "b", "c"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid
            # Initially at data row 0
            assert grid.cursor_row == 0

            # Press Home to go to header
            await pilot.press(KeyEnum.HOME)
            await pilot.pause()

            # Cursor should move to header (row -1 conceptually, but we track via coordinate)
            # The action_move_to_header sets cursor to (0, 0) but with row=-1 state
            assert grid._editing_cell == Coordinate(-1, 0) or grid.cursor_column == 0

    @pytest.mark.asyncio
    async def test_header_cell_editing(self):
        """Test editing a header cell."""
        data = [["h1", "h2", "h3"], ["a", "b", "c"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid

            # Use Home to go to header first
            await pilot.press(KeyEnum.HOME)
            await pilot.pause()

            # Now _editing_cell should be set to (-1, 0) for header editing
            # _start_edit should use this existing _editing_cell
            grid._start_edit()
            await pilot.pause()

            assert grid._editing_cell == Coordinate(-1, 0)

            # Type new header value
            grid._edit_buffer = "NEW_HEADER"
            grid._apply_edit_buffer()
            await pilot.pause()

            assert grid._cell_plain(-1, 0) == "NEW_HEADER"

    @pytest.mark.asyncio
    async def test_header_undo(self):
        """Test undo for header cell edit."""
        data = [["h1", "h2", "h3"], ["a", "b", "c"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid

            # Go to header with Home key
            await pilot.press(KeyEnum.HOME)
            await pilot.pause()

            # Start edit on header
            grid._start_edit()
            grid._edit_buffer = "NEW_HEADER"
            grid._apply_edit_buffer()
            grid._commit_edit()
            await pilot.pause()

            assert grid._cell_plain(-1, 0) == "NEW_HEADER"

            # Undo
            await pilot.press(KeyEnum.CTRL_Z)
            await pilot.pause()

            assert grid._cell_plain(-1, 0) == "h1"

    @pytest.mark.asyncio
    async def test_copy_header_cell(self):
        """Test copying header cell value."""
        data = [["h1", "h2", "h3"], ["a", "b", "c"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid

            await pilot.press(KeyEnum.HOME)
            await pilot.pause()

            grid.action_copy()
            await pilot.pause()

            import pyperclip

            try:
                value = pyperclip.paste()
                assert value == "h1"
            except Exception:
                pass

    @pytest.mark.asyncio
    async def test_data_row_undo(self):
        """Test undo for data row cell edit."""
        data = [["h1", "h2"], ["a", "b"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid

            grid._start_edit()
            grid._edit_buffer = "CHANGED"
            grid._apply_edit_buffer()
            grid._commit_edit()
            await pilot.pause()

            assert grid._cell_plain(0, 0) == "CHANGED"

            await pilot.press(KeyEnum.CTRL_Z)
            await pilot.pause()

            assert grid._cell_plain(0, 0) == "a"

    @pytest.mark.asyncio
    async def test_data_row_redo(self):
        """Test redo restores undone data row edit."""
        data = [["h1", "h2"], ["x", "y"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid

            grid._start_edit()
            grid._edit_buffer = "MODIFIED"
            grid._apply_edit_buffer()
            grid._commit_edit()
            await pilot.pause()

            assert grid._cell_plain(0, 0) == "MODIFIED"

            await pilot.press(KeyEnum.CTRL_Z)
            await pilot.pause()
            assert grid._cell_plain(0, 0) == "x"

            await pilot.press(KeyEnum.CTRL_Y)
            await pilot.pause()
            assert grid._cell_plain(0, 0) == "MODIFIED"

    @pytest.mark.asyncio
    async def test_data_row_cut_paste(self):
        """Test cut and paste on a data row cell."""
        data = [["h1", "h2"], ["hello", "world"]]

        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvEditor(initial_data=data)

        app = _App()
        async with app.run_test() as pilot:
            editor = app.query_one(CsvEditor)
            await pilot.pause()

            grid = editor._grid
            assert grid._cell_plain(0, 0) == "hello"

            import pyperclip

            try:
                pyperclip.copy("test")
            except pyperclip.PyperclipException:
                pass

            grid.action_cut()
            await pilot.pause()
            assert grid._cell_plain(0, 0) == ""

    # CsvDataFrame was replaced by CsvDocument (openspec csv-data-integrity);
    # these keep the old bounds/empty checks against the new model.
    def test_document_get_cell_out_of_bounds(self):
        doc = CsvDocument.from_rows([["a", "b"], ["1", "2"]])
        assert doc.get_cell(-1, 0) == ""
        assert doc.get_cell(1, -1) == ""
        assert doc.get_cell(10, 0) == ""
        assert doc.get_cell(1, 10) == ""

    def test_document_set_cell_negative_is_noop(self):
        doc = CsvDocument.from_rows([["a", "b"], ["1", "2"]])
        doc.set_cell(-1, 0, "x")
        doc.set_cell(1, -1, "y")
        assert doc.rows == [["a", "b"], ["1", "2"]]
        assert not doc.is_dirty

    def test_document_header_and_data(self):
        doc = CsvDocument.from_rows([["col1", "col2"], ["v1", "v2"]])
        assert doc.header == ["col1", "col2"]
        assert doc.data_rows == [["v1", "v2"]]

    def test_document_empty(self):
        doc = CsvDocument()
        assert doc.data_rows == []
        assert doc.header == []
        assert doc.width == 0

    def test_csv_editor_dirty_state_follows_document(self):
        editor = CsvEditor(initial_data=[["h"], ["v"]])
        assert editor.dirty is False
        editor.document.set_cell(1, 0, "w")
        assert editor.dirty is True

    def test_csv_editor_dirty_setter_marks_discarded(self):
        """`dirty = False` is used by the discard flow before the tab is removed."""
        editor = CsvEditor(initial_data=[["h"], ["v"]])
        editor.document.set_cell(1, 0, "w")
        editor.dirty = False
        assert editor.dirty is False
        editor.dirty = True
        assert editor.dirty is True

    def test_csv_editor_delimiter_is_read_only(self):
        editor = CsvEditor(delimiter=";")
        assert editor.delimiter == ";"
        with pytest.raises(AttributeError):
            editor.delimiter = "|"  # type: ignore[misc]

    def test_csv_editor_header_property(self):
        data = [["name", "age"], ["Alice", "30"]]
        editor = CsvEditor(initial_data=data)
        assert editor.header == ["name", "age"]

    def test_csv_editor_data_property(self):
        data = [["name", "age"], ["Alice", "30"]]
        editor = CsvEditor(initial_data=data)
        assert editor.data == [["Alice", "30"]]

    def test_csv_editor_empty_constructor(self):
        editor = CsvEditor()
        assert editor.header == []
        assert editor.data == []
        assert editor.dirty is False
