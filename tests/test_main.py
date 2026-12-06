import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from textual.app import App
from textual.widgets import Button, Static, TabbedContent

from conftest import wait_workers
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.editing.keys import KeyEnum
from mufoed_cli.editor import EditorTextArea
from mufoed_cli.editors.csv_editor import CsvEditor
from mufoed_cli.ui.modals import (
    DeleteConfirmModal,
    FilenamePromptModal,
    InfoModal,
    SaveDiscardCancelModal,
    SettingsModal,
)

IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_-]*$")


class TestBindings:
    def test_bindings_key_format(self):
        for binding in MufoedCliApp.BINDINGS:
            assert binding.key is not None
            assert binding.action is not None

    def test_primary_bindings_use_ctrl(self):
        primary_actions = {
            "quit",
            "save_file",
            "close_tab",
            "toggle_sidebar",
            "new_file",
            "select_all",
            "undo",
            "redo",
        }
        for binding in MufoedCliApp.BINDINGS:
            if binding.action in primary_actions:
                assert binding.key.startswith("ctrl+"), (
                    f"Binding for {binding.action} should use ctrl+ prefix, got {binding.key}"
                )

    def test_tab_number_bindings_use_ctrl(self):
        tab_actions = {f"select_tab_{i}" for i in range(1, 10)}
        for binding in MufoedCliApp.BINDINGS:
            if binding.action in tab_actions:
                assert binding.key.startswith("ctrl+")

    def test_toggle_focus_binding(self):
        focus_bindings = [b for b in MufoedCliApp.BINDINGS if b.action == "toggle_focus"]
        assert len(focus_bindings) == 1
        assert focus_bindings[0].key == KeyEnum.ALT_TAB

    def test_new_file_binding(self):
        new_file_bindings = [b for b in MufoedCliApp.BINDINGS if b.action == "new_file"]
        assert len(new_file_bindings) == 1
        assert new_file_bindings[0].key == KeyEnum.CTRL_N

    def test_binding_count(self):
        assert len(MufoedCliApp.BINDINGS) == 28  # + Ctrl+Shift+S, Ctrl+F/R/G, Ctrl+O, Alt+P


class TestTabIDSanitization:
    @pytest.mark.parametrize(
        "filename",
        [
            "main.py",
            "README.md",
            "config.toml",
            "file.with.dots.json",
            "simple",
            "my-script.sh",
            "data.yaml",
            "style.css",
            "app.js",
        ],
    )
    def test_pane_id_is_valid_identifier(self, filename):
        safe_name = filename.replace(".", "-")
        pane_id = f"tab-{safe_name}-0"
        assert IDENTIFIER_RE.match(pane_id), f"{pane_id} is not a valid Textual identifier"

    @pytest.mark.parametrize(
        "filename",
        [
            "main.py",
            "README.md",
            "config.toml",
            "file.with.dots.json",
        ],
    )
    def test_pane_id_has_no_dots(self, filename):
        safe_name = filename.replace(".", "-")
        pane_id = f"tab-{safe_name}-0"
        assert "." not in pane_id

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "filename",
        [
            "<1as.md",
            "name with spaces.md",
            "x@y.md",
            "a:b.md",
        ],
    )
    async def test_special_char_files_open_without_crash(self, filename, tmp_path):
        file_path = tmp_path / filename
        file_path.write_text("content", encoding="utf-8")

        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app._open_file_in_tab(file_path)
            await pilot.pause()

            tabs = app.query_one("#main-tabs", TabbedContent)
            assert tabs.tab_count == 1
            assert tabs.active is not None


class TestAppInit:
    def test_initial_open_files_empty(self):
        app = MufoedCliApp()
        assert app.tab_manager._open_files == {}

    def test_sidebar_visible_initially(self):
        app = MufoedCliApp()
        assert app._sidebar_visible is True

    def test_default_root_dir(self):
        app = MufoedCliApp()
        assert app._root_dir.is_dir()

    def test_start_path_directory_sets_root(self, tmp_path):
        app = MufoedCliApp(start_path=tmp_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file is None

    def test_start_path_file_sets_root_and_startup(self, tmp_path):
        file_path = tmp_path / "notes.md"
        file_path.write_text("# hello", encoding="utf-8")
        app = MufoedCliApp(start_path=file_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file == file_path.resolve()

    def test_start_path_missing_file_sets_root_and_startup(self, tmp_path):
        file_path = tmp_path / "new-notes.md"
        app = MufoedCliApp(start_path=file_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file == file_path.resolve()

    @pytest.mark.asyncio
    async def test_new_file_save_and_close_uses_current_editor(self):
        app = MufoedCliApp()
        async with app.run_test() as pilot:
            app.action_new_file()
            await pilot.pause()

            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            editor.text = "hello"
            editor.dirty = True

            app.action_save_file()
            await pilot.pause()
            assert isinstance(app.screen, FilenamePromptModal)
            await pilot.press("escape")
            await pilot.pause()

            app.action_close_tab()
            await pilot.pause()
            assert isinstance(app.screen, SaveDiscardCancelModal)

    @pytest.mark.asyncio
    async def test_ctrl_number_selects_tab(self, tmp_path):
        file_a = tmp_path / "a.md"
        file_b = tmp_path / "b.md"
        file_c = tmp_path / "c.md"
        file_a.write_text("a", encoding="utf-8")
        file_b.write_text("b", encoding="utf-8")
        file_c.write_text("c", encoding="utf-8")

        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app._open_file_in_tab(file_a)
            await pilot.pause()
            app._open_file_in_tab(file_b)
            await pilot.pause()
            app._open_file_in_tab(file_c)
            await pilot.pause()

            tabs = app.query_one("#main-tabs", TabbedContent)
            assert tabs.active_pane is not None

            app.action_select_tab_1()
            await pilot.pause()
            active_1 = tabs.active_pane
            assert active_1 is not None
            content_1 = getattr(active_1, "_vg_editor", None)
            assert content_1 is not None
            assert content_1.file_path.name == "a.md"

            app.action_select_tab_2()
            await pilot.pause()
            active_2 = tabs.active_pane
            assert active_2 is not None
            content_2 = getattr(active_2, "_vg_editor", None)
            assert content_2 is not None
            assert content_2.file_path.name == "b.md"

            app.action_select_tab_3()
            await pilot.pause()
            active_3 = tabs.active_pane
            assert active_3 is not None
            content_3 = getattr(active_3, "_vg_editor", None)
            assert content_3 is not None
            assert content_3.file_path.name == "c.md"

    @pytest.mark.asyncio
    async def test_settings_modal_saves_csv_delimiter(self, tmp_path):
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app.action_open_settings()
            await pilot.pause()
            assert isinstance(app.screen, SettingsModal)
            from conftest import answer_settings

            await answer_settings(pilot, ";")
            assert app.config_manager.csv_delimiter == ";"

    @pytest.mark.asyncio
    async def test_open_startup_file_creates_missing_file(self, tmp_path):
        file_path = tmp_path / "missing.md"
        app = MufoedCliApp(start_path=file_path)
        async with app.run_test() as pilot:
            await pilot.pause()
            assert file_path.exists()

            tabs = app.query_one("#main-tabs", TabbedContent)
            assert tabs.tab_count == 1

    @pytest.mark.asyncio
    async def test_open_file_with_special_chars_in_name(self, tmp_path):
        file_path = tmp_path / "<1as.md"
        file_path.write_text("sample", encoding="utf-8")

        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app._open_file_in_tab(file_path)
            await pilot.pause()

            tabs = app.query_one("#main-tabs", TabbedContent)
            assert tabs.tab_count == 1
            assert tabs.active is not None
            assert "<" not in tabs.active

    def test_extract_pdf_text_formats_pages(self, monkeypatch, tmp_path):
        class FakePage:
            def __init__(self, text):
                self._text = text

            def extract_text(self, layout=True):
                assert layout is True
                return self._text

        class FakePdf:
            is_encrypted = False

            def __init__(self):
                self.pages = [FakePage("One"), FakePage("Two")]
                self.doc = SimpleNamespace(is_encrypted=False)

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        def fake_open(_path):
            return FakePdf()

        monkeypatch.setattr(
            "mufoed_cli.managers.file_manager.pdfplumber",
            SimpleNamespace(open=fake_open),
            raising=False,
        )
        from mufoed_cli.managers.file_manager import FileManager

        out = FileManager.extract_pdf_text(tmp_path / "sample.pdf")
        assert out == "--- Page 1 ---\nOne\n\n--- Page 2 ---\nTwo"

    def test_extract_pdf_text_rejects_encrypted(self, monkeypatch, tmp_path):
        class FakePdf:
            is_encrypted = True

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        monkeypatch.setattr(
            "mufoed_cli.managers.file_manager.pdfplumber",
            SimpleNamespace(open=lambda _path: FakePdf()),
            raising=False,
        )
        from mufoed_cli.managers.file_manager import FileManager

        with pytest.raises(RuntimeError):
            FileManager.extract_pdf_text(tmp_path / "secret.pdf")

    @pytest.mark.asyncio
    async def test_open_pdf_sets_editor_read_only(self, monkeypatch, tmp_path):
        file_path = tmp_path / "doc.pdf"
        file_path.write_bytes(b"%PDF-1.4")

        class FakePdf:
            is_encrypted = False

            def __init__(self):
                self.pages = [SimpleNamespace(extract_text=lambda layout=True: "PDF text")]
                self.doc = SimpleNamespace(is_encrypted=False)

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        monkeypatch.setattr(
            "mufoed_cli.managers.file_manager.pdfplumber",
            SimpleNamespace(open=lambda _path: FakePdf()),
            raising=False,
        )

        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app._open_file_in_tab(file_path)
            # The PDF text is extracted in a thread worker, then the tab mounts
            await wait_workers(pilot, "pdf")
            await pilot.pause()
            await pilot.pause()

            tabs = app.query_one("#main-tabs", TabbedContent)
            pane = tabs.active_pane
            assert pane is not None
            editor = getattr(pane, "_vg_editor", None)
            assert editor is not None
            assert isinstance(editor, EditorTextArea)
            assert editor.read_only is True
            assert "PDF text" in editor.text


class TestSaveDiscardCancelModal:
    @pytest.mark.parametrize(
        ("click", "keys", "expected"),
        [("#save", (), "save"), ("#discard", (), "discard"), (None, ("escape",), "cancel")],
    )
    async def test_modal_result(self, click, keys, expected):
        from conftest import modal_result

        assert await modal_result(SaveDiscardCancelModal("test.md"), *keys, click=click) == [
            expected
        ]

    def test_modal_stores_filename(self):
        modal = SaveDiscardCancelModal("notes.md")
        assert modal.filename == "notes.md"


class TestConfigManagerEdges:
    """Test ConfigManager error paths and edge cases."""

    def test_corrupt_json_falls_back_to_default(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text("{invalid json!!!", encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_non_dict_config_falls_back(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('["not", "a", "dict"]', encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_missing_csv_section_falls_back(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('{"other": 1}', encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_csv_section_not_dict_falls_back(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('{"csv": [1, 2, 3]}', encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_delimiter_not_string_falls_back(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('{"csv": {"delimiter": 42}}', encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_delimiter_too_long_falls_back(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text('{"csv": {"delimiter": ";;"}}', encoding="utf-8")

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","

    def test_set_delimiter_persists_to_disk(self, tmp_path):
        config_file = tmp_path / "config.json"

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        mgr.csv_delimiter = ";"
        assert mgr.csv_delimiter == ";"

        import json

        raw = json.loads(config_file.read_text(encoding="utf-8"))
        assert raw["csv"]["delimiter"] == ";"

    def test_default_creates_config_nonexistent(self, tmp_path):
        config_file = tmp_path / "nonexistent" / "config.json"

        from mufoed_cli.managers.config_manager import ConfigManager

        mgr = ConfigManager(config_file)
        assert mgr.csv_delimiter == ","


class TestFileManager:
    """Test FileManager static methods."""

    def test_read_text_file(self, tmp_path):
        file_path = tmp_path / "test.txt"
        file_path.write_text("hello world", encoding="utf-8")

        from mufoed_cli.managers.file_manager import FileManager

        assert FileManager.read_text_file(file_path) == "hello world"

    def test_read_text_file_raises_on_missing(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        with pytest.raises(OSError):
            FileManager.read_text_file(tmp_path / "nonexistent.txt")

    def test_write_text_file(self, tmp_path):
        file_path = tmp_path / "output.txt"

        from mufoed_cli.managers.file_manager import FileManager

        FileManager.write_text_file(file_path, "content")

        assert file_path.read_text(encoding="utf-8") == "content"

    # parse_csv was replaced by read_csv (openspec csv-data-integrity).
    def test_read_csv_comma_delimiter(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "a.csv"
        path.write_text("a,b,c\n1,2,3", encoding="utf-8")
        doc = FileManager.read_csv(path, ";")
        assert doc.delimiter == ","
        assert doc.rows == [["a", "b", "c"], ["1", "2", "3"]]

    def test_read_csv_detects_semicolon(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "a.csv"
        path.write_text("x;y\n4;5", encoding="utf-8")
        doc = FileManager.read_csv(path, ",")
        assert doc.delimiter == ";"
        assert doc.rows == [["x", "y"], ["4", "5"]]

    def test_read_csv_empty_file_uses_default(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "empty.csv"
        path.write_text("", encoding="utf-8")
        doc = FileManager.read_csv(path, "|")
        assert doc.delimiter == "|"
        assert doc.rows == []
        assert not doc.is_dirty

    def test_read_csv_single_row(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "a.csv"
        path.write_text("only,row", encoding="utf-8")
        assert FileManager.read_csv(path, ",").rows == [["only", "row"]]

    def test_read_csv_tsv_is_tab(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "a.tsv"
        path.write_text("a,b\tc\n", encoding="utf-8")
        assert FileManager.read_csv(path, ",").rows == [["a,b", "c"]]

    def test_read_csv_keeps_crlf(self, tmp_path):
        from mufoed_cli.managers.file_manager import FileManager

        path = tmp_path / "a.csv"
        path.write_bytes(b"a,b\r\n1,2\r\n")
        doc = FileManager.read_csv(path, ",")
        assert doc.text == "a,b\r\n1,2\r\n"
        assert doc.newline == "\r\n"

    @pytest.mark.asyncio
    async def test_read_and_save_sample_file_unchanged_is_byte_identical(self, tmp_path):
        import filecmp
        import shutil

        from conftest import REPO_ROOT
        from mufoed_cli.managers.file_manager import FileManager

        original = REPO_ROOT / "sample-files" / "endpoints.csv"
        copy = tmp_path / "endpoints.csv"
        shutil.copyfile(original, copy)
        editor = CsvEditor(document=FileManager.read_csv(copy, ","), file_path=copy)

        class _App(App):
            def compose(self):
                yield editor

        async with _App().run_test() as pilot:
            await pilot.pause()
            assert editor.dirty is False
            FileManager.save_document(editor, copy)

        assert filecmp.cmp(original, copy, shallow=False)

    @pytest.mark.asyncio
    async def test_save_document_text_editor(self, tmp_path):
        file_path = tmp_path / "save_test.txt"
        editor = EditorTextArea("saved content", file_path=None, language=None)

        class _App(App):
            def compose(self):
                yield editor

        from mufoed_cli.managers.file_manager import FileManager

        async with _App().run_test() as pilot:
            await pilot.pause()
            FileManager.save_document(editor, file_path)

        assert file_path.read_text(encoding="utf-8") == "saved content"
        assert editor.file_path == file_path
        assert editor.dirty is False

    @pytest.mark.asyncio
    async def test_save_document_csv_editor(self, tmp_path):
        file_path = tmp_path / "data.csv"
        data = [["h1", "h2"], ["a", "b"]]
        editor = CsvEditor(initial_data=data)

        class _App(App):
            def compose(self):
                yield editor

        from mufoed_cli.managers.file_manager import FileManager

        async with _App().run_test() as pilot:
            await pilot.pause()
            FileManager.save_document(editor, file_path)

        assert file_path.read_bytes() == b"h1,h2\na,b\n"
        assert editor.file_path == file_path
        assert editor.dirty is False

    def test_extract_pdf_text_no_pdfplumber(self, monkeypatch, tmp_path):
        monkeypatch.setattr("mufoed_cli.managers.file_manager.pdfplumber", None)
        from mufoed_cli.managers.file_manager import FileManager

        with pytest.raises(RuntimeError, match="not installed"):
            FileManager.extract_pdf_text(tmp_path / "fake.pdf")


class TestDeleteConfirmModal:
    """Test DeleteConfirmModal behavior."""

    async def test_confirm_yes_dismisses_true(self):
        from conftest import modal_result

        assert await modal_result(DeleteConfirmModal(Path("t.txt")), click="#confirm-delete") == [
            True
        ]

    async def test_confirm_no_and_escape_dismiss_false(self):
        from conftest import modal_result

        assert await modal_result(DeleteConfirmModal(Path("t.txt")), click="#cancel-delete") == [
            False
        ]
        assert await modal_result(DeleteConfirmModal(Path("t.txt")), "escape") == [False]

    def test_stores_path(self):
        p = Path("some/file.txt")
        assert DeleteConfirmModal(p).path == p


class TestInfoModal:
    """Test InfoModal behavior."""

    def test_stores_message(self):
        modal = InfoModal("Something happened")
        assert modal.message == "Something happened"

    @pytest.mark.asyncio
    async def test_ok_button_present(self):
        modal = InfoModal("test")

        class _App(App):
            def on_mount(self):
                self.push_screen(modal)

        async with _App().run_test() as pilot:
            await pilot.pause()
            assert modal.query_one("#ok", Button) is not None

    @pytest.mark.asyncio
    async def test_message_widget_present(self):
        modal = InfoModal("hello world")

        class _App(App):
            def on_mount(self):
                self.push_screen(modal)

        async with _App().run_test() as pilot:
            await pilot.pause()
            static = modal.query_one("#info-message", Static)
            assert static is not None


class TestCommandLineOptions:
    def test_version_prints_and_creates_nothing(self, tmp_path, capsys, monkeypatch):
        from mufoed_cli import app as app_module

        monkeypatch.setattr(app_module.MufoedCliApp, "run", lambda self: pytest.fail("ran"))
        app_module.main(["--version"])
        assert capsys.readouterr().out == f"mufoed-cli {app_module.package_version()}\n"
        assert not (tmp_path / "--version").exists()

    @pytest.mark.parametrize("flag", ["-h", "--help"])
    def test_help_prints_usage(self, flag, tmp_path, capsys, monkeypatch):
        from mufoed_cli import app as app_module

        monkeypatch.setattr(app_module.MufoedCliApp, "run", lambda self: pytest.fail("ran"))
        app_module.main([flag])
        assert capsys.readouterr().out.startswith("usage: mufoed-cli [PATH]")
        assert list(tmp_path.iterdir()) == []
