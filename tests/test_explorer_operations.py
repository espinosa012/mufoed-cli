"""explorer-operations: new file / folder and rename / move from the explorer."""

from __future__ import annotations

import errno
from pathlib import Path

import pytest

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.ui.modals import FilenamePromptModal
from vg_notebook.ui.widgets import AsciiDirectoryTree


def _touch(root: Path, *relative: str, text: str = "x\n") -> None:
    for rel in relative:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


async def _wait(pilot, times: int = 8) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


async def _answer(pilot, value: str) -> None:
    screen = pilot.app.screen
    assert isinstance(screen, FilenamePromptModal), screen
    screen.query_one("#filename-input").value = value
    await pilot.press("enter")
    await _wait(pilot)


def _tree(app: VgNotebookApp) -> AsciiDirectoryTree:
    return app.query_one("#sidebar", AsciiDirectoryTree)


async def _select(pilot, app: VgNotebookApp, path: Path) -> None:
    """Put the explorer's cursor on ``path`` (expanding its folders)."""
    tree = _tree(app)
    tree.focus()
    await _wait(pilot)
    node = tree.root
    for part in path.relative_to(Path(tree.root.data.path)).parts:
        node.expand()
        await _wait(pilot)
        node = next(c for c in node.children if Path(c.data.path).name == part)
    tree.move_cursor(node)
    await _wait(pilot)
    assert tree.selected_path() == path


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


# ==================== FileManager ====================


class TestFileManager:
    def test_create_file_with_parents_and_existing(self, tmp_path: Path):
        FileManager.create_file(tmp_path / "a/b/c.md")
        assert (tmp_path / "a/b/c.md").read_text() == ""
        with pytest.raises(FileExistsError):
            FileManager.create_file(tmp_path / "a/b/c.md")

    def test_create_folder(self, tmp_path: Path):
        FileManager.create_folder(tmp_path / "x/y")
        assert (tmp_path / "x/y").is_dir()
        with pytest.raises(FileExistsError):
            FileManager.create_folder(tmp_path / "x/y")

    def test_move_and_existing_target(self, tmp_path: Path):
        _touch(tmp_path, "a.md", "b.md")
        FileManager.move(tmp_path / "a.md", tmp_path / "d/a2.md")
        assert (tmp_path / "d/a2.md").exists() and not (tmp_path / "a.md").exists()
        with pytest.raises(FileExistsError):
            FileManager.move(tmp_path / "b.md", tmp_path / "d/a2.md")

    def test_move_across_file_systems(self, tmp_path: Path, monkeypatch):
        _touch(tmp_path, "a.md")
        calls: list[tuple[str, str]] = []

        def fake_rename(self, target):
            raise OSError(errno.EXDEV, "cross-device")

        monkeypatch.setattr(Path, "rename", fake_rename)
        monkeypatch.setattr(
            "vg_notebook.managers.file_manager.shutil.move",
            lambda s, t: calls.append((s, t)),
        )
        FileManager.move(tmp_path / "a.md", tmp_path / "b.md")
        assert calls == [(str(tmp_path / "a.md"), str(tmp_path / "b.md"))]


# ==================== App flows ====================


class TestCreate:
    async def test_new_file_in_the_selected_folder_opens_it(self, tmp_path: Path):
        _touch(tmp_path, "notas/x.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _select(pilot, app, tmp_path / "notas")
            await pilot.press("f4")
            await _wait(pilot)
            screen = app.screen
            assert isinstance(screen, FilenamePromptModal)
            assert screen.value == "notas/"
            await _answer(pilot, "notas/2026/plan.md")
            assert (tmp_path / "notas/2026/plan.md").read_text() == ""
            content = app.tab_manager.get_current_content()
            assert isinstance(content, EditorTextArea)
            assert content.file_path == tmp_path / "notas/2026/plan.md"

    async def test_new_file_prefills_the_folder_of_a_selected_file(self, tmp_path: Path):
        _touch(tmp_path, "notas/x.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _select(pilot, app, tmp_path / "notas/x.md")
            await pilot.press("f4")
            await _wait(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert app.screen.value == "notas/"

    async def test_new_folder_and_existing(self, tmp_path: Path, monkeypatch):
        _touch(tmp_path, "notas/x.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await _select(pilot, app, tmp_path / "notas/x.md")
            await pilot.press("f7")
            await _wait(pilot)
            await _answer(pilot, "nueva")
            assert (tmp_path / "nueva").is_dir()
            await pilot.press("f7")
            await _wait(pilot)
            await _answer(pilot, "notas")
            assert notes[-1] == "notas already exists"

    async def test_escape_cancels(self, tmp_path: Path):
        app = VgNotebookApp()
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            _tree(app).focus()
            await pilot.press("f4")
            await _wait(pilot)
            await pilot.press(*"zz.md", "escape")
            await _wait(pilot)
            assert not (tmp_path / "zz.md").exists()
            assert not isinstance(app.screen, FilenamePromptModal)


class TestMove:
    async def test_rename_an_open_dirty_file(self, tmp_path: Path):
        _touch(tmp_path, "a.md")
        app = VgNotebookApp(start_path=tmp_path / "a.md")
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await pilot.press("z")
            await settle(pilot)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea) and editor.dirty
            await _select(pilot, app, tmp_path / "a.md")
            await pilot.press("f2")
            await _wait(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert app.screen.value == "a.md"
            await _answer(pilot, "docs/b.md")
            assert (tmp_path / "docs/b.md").exists() and not (tmp_path / "a.md").exists()
            assert editor.file_path == tmp_path / "docs/b.md"
            assert editor.dirty and editor.text.startswith("z")
            labels = [str(tab.label) for tab in app.query("ContentTab")]
            assert "b.md*" in "".join(labels)
            assert app.tab_manager.is_file_open(tmp_path / "docs/b.md")
            assert not app.tab_manager.is_file_open(tmp_path / "a.md")

    async def test_move_a_folder_with_open_files_then_save(self, tmp_path: Path):
        _touch(tmp_path, "notas/plan.md", text="uno\n")
        # Start in the folder: starting with a file would make its folder the root.
        app = VgNotebookApp(start_path=tmp_path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(tmp_path / "notas/plan.md")
            await _wait(pilot)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            editor.focus()
            await pilot.press("x")
            assert editor.dirty
            await _select(pilot, app, tmp_path / "notas")
            await pilot.press("f2")
            await _wait(pilot)
            await _answer(pilot, "archivo/notas")
            moved = tmp_path / "archivo/notas/plan.md"
            assert moved.exists() and not (tmp_path / "notas").exists()
            assert app.tab_manager.editor_for_path(moved) is editor
            assert editor.file_path == moved
            app.tab_manager.focus_open_file(moved)
            await _wait(pilot)
            await pilot.press("ctrl+s")
            await _wait(pilot)
            assert moved.read_text() == "xuno\n"

    async def test_language_follows_the_new_extension(self, tmp_path: Path):
        _touch(tmp_path, "a.txt", text="{}\n")
        app = VgNotebookApp(start_path=tmp_path / "a.txt")
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _select(pilot, app, tmp_path / "a.txt")
            await pilot.press("f2")
            await _wait(pilot)
            await _answer(pilot, "a.json")
            editor = app.tab_manager.editor_for_path(tmp_path / "a.json")
            assert isinstance(editor, EditorTextArea)
            assert editor.language == "json"

    async def test_invalid_moves_change_nothing(self, tmp_path: Path, monkeypatch):
        _touch(tmp_path, "notas/plan.md", "otro.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await _select(pilot, app, tmp_path / "notas")
            await pilot.press("f2")
            await _wait(pilot)
            await _answer(pilot, "notas/sub")
            assert notes[-1] == "A folder cannot be moved inside itself"
            await pilot.press("f2")
            await _wait(pilot)
            await _answer(pilot, "otro.md")
            assert notes[-1] == "otro.md already exists"
            assert (tmp_path / "notas/plan.md").exists()
            app._prompt_move(tmp_path)
            await _wait(pilot)
            assert notes[-1] == "The explorer root cannot be renamed"
            assert not isinstance(app.screen, FilenamePromptModal)


class TestPaletteAndFilter:
    async def test_palette_actions_use_the_explorer_selection(self, tmp_path: Path):
        _touch(tmp_path, "notas/plan.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _select(pilot, app, tmp_path / "notas/plan.md")
            await app.run_action("explorer_rename")
            await _wait(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert app.screen.value == "notas/plan.md"
            await pilot.press("escape")
            await _wait(pilot)
            await app.run_action("explorer_new_folder")
            await _wait(pilot)
            assert isinstance(app.screen, FilenamePromptModal)
            assert app.screen.value == "notas/"

    async def test_create_while_filtering_keeps_the_filter(self, tmp_path: Path):
        _touch(tmp_path, "plan.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            tree = _tree(app)
            tree.focus()
            await pilot.press(*"plan")
            await _wait(pilot)
            await pilot.press("f4")
            await _wait(pilot)
            await _answer(pilot, "plan2.md")
            await _wait(pilot)
            assert (tmp_path / "plan2.md").exists()
            assert tree.is_filtering
            names = [Path(c.data.path).name for c in tree.root.children]
            assert names == ["plan.md", "plan2.md"]
