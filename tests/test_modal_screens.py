"""Scenario tests for openspec change modal-screens-refactor."""

from __future__ import annotations

from pathlib import Path

import pytest
from textual.app import App, ComposeResult
from textual.widgets import TabbedContent

from conftest import answer_filename, settle, wait_workers
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.ui.modals import (
    ConfirmModal,
    FilenamePromptModal,
    SaveDiscardCancelModal,
)
from vg_notebook.ui.modals.path_completer import PathCompleterInput, PathInput, PathSuggester


def _labels(app) -> list[str]:
    tabs = app.query_one("#main-tabs", TabbedContent)
    return [str(t.label) for t in tabs.query("ContentTab")]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    folder = tmp_path / "root"
    folder.mkdir()
    return folder


# ----------------------------------------------------- autocompletado (D4)


class TestCompletions:
    def test_relative_to_root_not_cwd(self, root: Path, tmp_path: Path, monkeypatch):
        (root / "notas").mkdir()
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        monkeypatch.chdir(elsewhere)
        assert PathSuggester(root).completions("no") == ["notas/"]

    def test_empty_prefix_lists_directories_sorted(self, root: Path):
        for name in ("drafts", "Docs", "zeta"):
            (root / name).mkdir()
        (root / "file.md").write_text("x", encoding="utf-8")
        assert PathSuggester(root).completions("") == ["Docs/", "drafts/", "zeta/"]

    def test_nested_and_absolute(self, root: Path):
        (root / "a" / "sub").mkdir(parents=True)
        assert PathSuggester(root).completions("a/s") == ["a/sub/"]
        absolute = f"{root}/a/s"
        assert PathSuggester(root).completions(absolute) == [f"{root}/a/sub/"]

    def test_home(self, tmp_path: Path, monkeypatch):
        home = tmp_path / "home"
        (home / "proyectos").mkdir(parents=True)
        monkeypatch.setenv("HOME", str(home))
        assert PathSuggester(tmp_path).completions("~/pro") == ["~/proyectos/"]

    def test_no_matches_or_missing_dir(self, root: Path):
        assert PathSuggester(root).completions("nada") == []
        assert PathSuggester(root).completions("no/existe/x") == []


class _CompleterApp(App):
    def __init__(self, root: Path) -> None:
        super().__init__()
        self.root = root

    def compose(self) -> ComposeResult:
        yield PathCompleterInput(root=self.root)


class TestTabCompletion:
    async def test_tab_cycles_and_typing_restarts(self, root: Path):
        (root / "docs").mkdir()
        (root / "drafts").mkdir()
        app = _CompleterApp(root)
        async with app.run_test() as pilot:
            field = app.query_one(PathInput)
            field.focus()
            await pilot.pause()
            seen = []
            for _ in range(3):
                await pilot.press("tab")
                seen.append(field.value)
            assert seen == ["docs/", "drafts/", "docs/"]
            field.value = ""
            await pilot.press("d", "r", "tab")
            assert field.value == "drafts/"

    async def test_tab_with_relative_directory(self, root: Path):
        (root / "notas").mkdir()
        app = _CompleterApp(root)
        async with app.run_test() as pilot:
            app.query_one(PathInput).focus()
            await pilot.press("n", "o", "tab")
            assert app.query_one(PathInput).value == "notas/"


# ------------------------------------------------------- petición modal (D3)


class TestPeticionModal:
    async def test_shortcuts_blocked_while_prompt_open(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await settle(pilot)
            app.tab_manager.get_current_content().insert("x")
            await pilot.press("ctrl+s")
            await settle(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            await pilot.press("ctrl+n", "ctrl+w", "ctrl+s")
            await settle(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert len(app.query_one("#main-tabs", TabbedContent).query("ContentTab")) == 1
            assert len(app.screen_stack) == 2  # one prompt over the main screen

    async def test_double_ctrl_s_opens_one_prompt(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await settle(pilot)
            await pilot.press("ctrl+s", "ctrl+s")
            await settle(pilot)
            prompts = [s for s in app.screen_stack if isinstance(s, FilenamePromptModal)]
            assert len(prompts) == 1

    async def test_empty_name_keeps_prompt_open(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await settle(pilot)
            await pilot.press("ctrl+s")
            await settle(pilot)
            await pilot.press("enter")
            await settle(pilot)
            assert isinstance(app.screen, FilenamePromptModal)


# --------------------------------------------------------- flujos (D2)


class TestFlujos:
    async def test_b10_close_cancel_close_asks_again(self, root: Path):
        target = root / "a.md"
        target.write_text("a", encoding="utf-8")
        app = VgNotebookApp(start_path=target)
        async with app.run_test() as pilot:
            await settle(pilot)
            app.query_one(EditorTextArea).insert("x")
            await pilot.press("ctrl+w")
            await settle(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.press("escape")
            await settle(pilot)
            await pilot.press("ctrl+w")
            await settle(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            assert target.read_text(encoding="utf-8") == "a"

    async def test_save_untitled_via_prompt(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await settle(pilot)
            app.tab_manager.get_current_content().insert("hola")
            await pilot.press("ctrl+s")
            await settle(pilot)
            await answer_filename(pilot, "nota")
            assert (root / "nota.md").read_text(encoding="utf-8") == "hola"
            assert _labels(app) == ["nota.md"]

    async def test_cancel_in_overwrite_stops_quit(self, root: Path):
        (root / "ideas.md").write_text("viejo", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await settle(pilot)
            app.tab_manager.get_current_content().insert("nuevo")
            await pilot.pause()
            app.action_quit()
            await settle(pilot)
            await pilot.click("#save")
            await settle(pilot)
            await answer_filename(pilot, "ideas")
            assert isinstance(app.screen, ConfirmModal)
            await pilot.press("escape")
            await settle(pilot)
            assert app.is_running
            assert (root / "ideas.md").read_text(encoding="utf-8") == "viejo"


# ------------------------------------------------------ guardar como (D5)


async def _open(app, pilot, path: Path) -> None:
    app._open_file_in_tab(path)
    await wait_workers(pilot, "pdf")  # PDFs are extracted in a thread worker
    await settle(pilot)


async def _save_as(app, pilot) -> None:
    app.action_save_as()
    await settle(pilot)


class TestGuardarComo:
    async def test_copy_with_new_name_keeps_original(self, root: Path):
        original = root / "notas.md"
        original.write_text("antes\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, original)
            app.query_one(EditorTextArea).insert("cambio ")
            await pilot.pause()
            await _save_as(app, pilot)
            await answer_filename(pilot, "copia")
            assert (root / "copia.md").read_text(encoding="utf-8") == "cambio antes\n"
            assert original.read_text(encoding="utf-8") == "antes\n"
            assert _labels(app) == ["copia.md"]

    async def test_prompt_prefilled_with_relative_path(self, root: Path):
        (root / "docs").mkdir()
        target = root / "docs" / "notas.md"
        target.write_text("x", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, target)
            await _save_as(app, pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert app.screen.value == "docs/notas.md"

    async def test_reopen_original_opens_new_tab(self, root: Path):
        original = root / "notas.md"
        original.write_text("n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, original)
            await _save_as(app, pilot)
            await answer_filename(pilot, "copia")
            await _open(app, pilot, original)
            assert _labels(app) == ["copia.md", "notas.md"]

    async def test_same_name_saves_without_confirmation(self, root: Path):
        target = root / "notas.md"
        target.write_text("a", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, target)
            app.query_one(EditorTextArea).insert("b")
            await pilot.pause()
            await _save_as(app, pilot)
            await answer_filename(pilot, app.screen.value)
            assert not isinstance(app.screen, ConfirmModal)
            assert target.read_text(encoding="utf-8") == "ba"
            assert _labels(app) == ["notas.md"]

    async def test_existing_destination_rejected(self, root: Path):
        target, other = root / "notas.md", root / "otro.md"
        target.write_text("n", encoding="utf-8")
        other.write_text("o", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, target)
            await _save_as(app, pilot)
            await answer_filename(pilot, "otro")
            assert isinstance(app.screen, ConfirmModal)
            await pilot.click("#confirm-no")
            await settle(pilot)
            assert other.read_text(encoding="utf-8") == "o"
            assert _labels(app) == ["notas.md"]

    async def test_read_only_warns_without_prompt(self, root: Path, monkeypatch):
        from types import SimpleNamespace

        class FakePdf:
            is_encrypted = False
            pages = [SimpleNamespace(extract_text=lambda layout=True: "texto")]

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        monkeypatch.setattr(
            "vg_notebook.managers.file_manager.pdfplumber",
            SimpleNamespace(open=lambda _path: FakePdf()),
            raising=False,
        )
        pdf = root / "doc.pdf"
        pdf.write_bytes(b"%PDF-1.4")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            messages: list[str] = []
            original_notify = app.notify
            monkeypatch.setattr(
                app,
                "notify",
                lambda m, *a, **k: (messages.append(str(m)), original_notify(m, *a, **k)),
            )
            await _open(app, pilot, pdf)
            await _save_as(app, pilot)
            assert not isinstance(app.screen, FilenamePromptModal)
            assert "This file is read-only" in messages

    async def test_save_as_from_command_palette(self, root: Path):
        from vg_notebook.ui.commands import SaveAsCommandProvider

        target = root / "notas.md"
        target.write_text("n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, target)
            hits = [hit async for hit in SaveAsCommandProvider(app.screen).search("save as")]
            assert hits
            hits[0].command()
            await settle(pilot, 3)
            assert isinstance(app.screen, FilenamePromptModal)

    async def test_ctrl_shift_s_binding(self, root: Path):
        target = root / "notas.md"
        target.write_text("n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _open(app, pilot, target)
            await pilot.press("ctrl+shift+s")
            await settle(pilot)
            assert isinstance(app.screen, FilenamePromptModal)


class TestAsteriscoSinTitulo:
    async def test_untitled_tab_shows_and_clears_star(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await pilot.press("ctrl+n")
            await settle(pilot)
            assert _labels(app) == ["untitled-1"]
            await pilot.press("h", "o", "l", "a")
            await settle(pilot)
            assert _labels(app) == ["untitled-1*"]
            await pilot.press(*["backspace"] * 4)
            await settle(pilot)
            assert _labels(app) == ["untitled-1"]
