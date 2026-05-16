import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from editor import EditorTextArea
from main import SaveDiscardCancelModal, VgNotebookApp
from textual.widgets import TabbedContent


IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_-]*$")


class TestBindings:
    def test_bindings_key_format(self):
        for binding in VgNotebookApp.BINDINGS:
            assert binding.key is not None
            assert binding.action is not None

    def test_primary_bindings_use_ctrl(self):
        primary_actions = {
            "quit", "save_file", "close_tab",
            "toggle_sidebar", "new_file", "toggle_focus", "select_all", "undo", "redo",
        }
        for binding in VgNotebookApp.BINDINGS:
            if binding.action in primary_actions:
                assert binding.key.startswith("ctrl+"), (
                    f"Binding for {binding.action} should use ctrl+ prefix, "
                    f"got {binding.key}"
                )

    def test_tab_number_bindings_use_ctrl(self):
        tab_actions = {f"select_tab_{i}" for i in range(1, 10)}
        for binding in VgNotebookApp.BINDINGS:
            if binding.action in tab_actions:
                assert binding.key.startswith("ctrl+")

    def test_toggle_focus_binding(self):
        focus_bindings = [
            b for b in VgNotebookApp.BINDINGS
            if b.action == "toggle_focus"
        ]
        assert len(focus_bindings) == 1
        assert focus_bindings[0].key == "ctrl+t"

    def test_new_file_binding(self):
        new_file_bindings = [
            b for b in VgNotebookApp.BINDINGS
            if b.action == "new_file"
        ]
        assert len(new_file_bindings) == 1
        assert new_file_bindings[0].key == "ctrl+n"

    def test_binding_count(self):
        assert len(VgNotebookApp.BINDINGS) == 18


class TestTabIDSanitization:
    @pytest.mark.parametrize("filename", [
        "main.py", "README.md", "config.toml",
        "file.with.dots.json", "simple", "my-script.sh",
        "data.yaml", "style.css", "app.js",
    ])
    def test_pane_id_is_valid_identifier(self, filename):
        safe_name = filename.replace(".", "-")
        pane_id = f"tab-{safe_name}-0"
        assert IDENTIFIER_RE.match(pane_id), (
            f"{pane_id} is not a valid Textual identifier"
        )

    @pytest.mark.parametrize("filename", [
        "main.py", "README.md", "config.toml",
        "file.with.dots.json",
    ])
    def test_pane_id_has_no_dots(self, filename):
        safe_name = filename.replace(".", "-")
        pane_id = f"tab-{safe_name}-0"
        assert "." not in pane_id

    @pytest.mark.parametrize("filename", [
        "<1as.md", "name with spaces.md", "x@y.md", "a:b.md", "a/b.md",
    ])
    def test_identifier_fragment_removes_invalid_chars(self, filename):
        app = VgNotebookApp()
        safe_name = app._safe_identifier_fragment(filename)
        pane_id = f"tab-{safe_name}-0"
        assert IDENTIFIER_RE.match(pane_id)


class TestAppInit:
    def test_initial_open_files_empty(self):
        app = VgNotebookApp()
        assert app._open_files == {}

    def test_sidebar_visible_initially(self):
        app = VgNotebookApp()
        assert app._sidebar_visible is True

    def test_default_root_dir(self):
        app = VgNotebookApp()
        assert app._root_dir.is_dir()

    def test_start_path_directory_sets_root(self, tmp_path):
        app = VgNotebookApp(start_path=tmp_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file is None

    def test_start_path_file_sets_root_and_startup(self, tmp_path):
        file_path = tmp_path / "notes.md"
        file_path.write_text("# hello", encoding="utf-8")
        app = VgNotebookApp(start_path=file_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file == file_path.resolve()

    def test_start_path_missing_file_sets_root_and_startup(self, tmp_path):
        file_path = tmp_path / "new-notes.md"
        app = VgNotebookApp(start_path=file_path)
        assert app._root_dir == tmp_path.resolve()
        assert app._startup_file == file_path.resolve()

    @pytest.mark.asyncio
    async def test_open_startup_file_creates_missing_file(self, tmp_path):
        file_path = tmp_path / "missing.md"
        app = VgNotebookApp(start_path=file_path)
        async with app.run_test() as pilot:
            await pilot.pause()
            assert file_path.exists()

            tabs = app.query_one("#main-tabs", TabbedContent)
            assert tabs.tab_count == 1

    @pytest.mark.asyncio
    async def test_open_file_with_special_chars_in_name(self, tmp_path):
        file_path = tmp_path / "<1as.md"
        file_path.write_text("sample", encoding="utf-8")

        app = VgNotebookApp(start_path=tmp_path)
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

        monkeypatch.setattr("main.pdfplumber", SimpleNamespace(open=fake_open), raising=False)
        app = VgNotebookApp(start_path=tmp_path)
        out = app._extract_pdf_text(tmp_path / "sample.pdf")
        assert out == "--- Page 1 ---\nOne\n\n--- Page 2 ---\nTwo"

    def test_extract_pdf_text_rejects_encrypted(self, monkeypatch, tmp_path):
        class FakePdf:
            is_encrypted = True

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

        monkeypatch.setattr("main.pdfplumber", SimpleNamespace(open=lambda _path: FakePdf()), raising=False)
        app = VgNotebookApp(start_path=tmp_path)
        with pytest.raises(RuntimeError):
            app._extract_pdf_text(tmp_path / "secret.pdf")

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

        monkeypatch.setattr("main.pdfplumber", SimpleNamespace(open=lambda _path: FakePdf()), raising=False)

        app = VgNotebookApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            app._open_file_in_tab(file_path)
            await pilot.pause()

            tabs = app.query_one("#main-tabs", TabbedContent)
            pane = tabs.active_pane
            assert pane is not None
            editor = pane.query_one(EditorTextArea)
            assert editor.read_only is True
            assert "PDF text" in editor.text


class TestSaveDiscardCancelModal:
    def test_modal_callback_save(self):
        results = []
        modal = SaveDiscardCancelModal("test.md", lambda r: results.append(r))
        modal._callback("save")
        assert results == ["save"]

    def test_modal_callback_discard(self):
        results = []
        modal = SaveDiscardCancelModal("test.md", lambda r: results.append(r))
        modal._callback("discard")
        assert results == ["discard"]

    def test_modal_callback_cancel(self):
        results = []
        modal = SaveDiscardCancelModal("test.md", lambda r: results.append(r))
        modal._callback("cancel")
        assert results == ["cancel"]

    def test_modal_stores_filename(self):
        modal = SaveDiscardCancelModal("notes.md", lambda r: None)
        assert modal.filename == "notes.md"
