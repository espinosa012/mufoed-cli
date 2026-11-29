"""quick-open: project file listing and the Ctrl+O palette."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from textual.command import CommandPalette

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.ui.commands import EditorCommandProvider, file_open_provider


def _touch(root: Path, *relative: str) -> None:
    for rel in relative:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")


def _names(root: Path, files: list[Path]) -> list[str]:
    return [path.relative_to(root).as_posix() for path in files]


class TestListProjectFiles:
    def test_skips_hidden_folders_and_noise_but_keeps_hidden_files(self, tmp_path: Path):
        _touch(
            tmp_path,
            ".env",
            "src/app.py",
            ".git/config",
            "src/__pycache__/app.pyc",
            "web/node_modules/x/index.js",
            ".venv/lib/a.py",
            "src/.hidden/b.py",
        )
        assert _names(tmp_path, FileManager.list_project_files(tmp_path)) == [
            ".env",
            "src/app.py",
        ]

    def test_sorted_case_insensitively(self, tmp_path: Path):
        _touch(tmp_path, "b.md", "A.md", "notas/2026/plan.md", "c.txt")
        assert _names(tmp_path, FileManager.list_project_files(tmp_path)) == [
            "A.md",
            "b.md",
            "c.txt",
            "notas/2026/plan.md",
        ]

    def test_limit(self, tmp_path: Path):
        _touch(tmp_path, *(f"f{i:02}.txt" for i in range(30)))
        assert len(FileManager.list_project_files(tmp_path, limit=10)) == 10

    @pytest.mark.skipif(not hasattr(os, "symlink"), reason="needs symlinks")
    def test_folder_symlinks_are_not_followed(self, tmp_path: Path):
        _touch(tmp_path, "real/a.md")
        (tmp_path / "loop").symlink_to(tmp_path, target_is_directory=True)
        assert _names(tmp_path, FileManager.list_project_files(tmp_path)) == ["real/a.md"]


class TestProvider:
    def test_bound_root(self, tmp_path: Path):
        provider = file_open_provider(tmp_path)
        assert provider.root == tmp_path
        assert file_open_provider(tmp_path / "x").root != provider.root

    def test_palette_command(self):
        assert ("open file", "quick_open") in [
            (n, a) for n, a, _h in EditorCommandProvider.COMMANDS
        ]


async def _open_with_palette(pilot, app: VgNotebookApp, query: str) -> None:
    await pilot.press("ctrl+o")
    await settle(pilot, 3)
    assert isinstance(app.screen, CommandPalette)
    await pilot.press(*query)
    # The palette searches in the background: wait for the hit to show up.
    for _ in range(50):
        await pilot.pause(0.05)
        if app.screen.query("CommandList Option") or app.screen.query("Option"):
            break
    await pilot.press("down", "enter")
    await settle(pilot, 3)


class TestQuickOpenInTheApp:
    async def test_open_by_a_piece_of_the_name(self, tmp_path: Path):
        _touch(tmp_path, "notas/2026/plan.md", "otro.txt")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _open_with_palette(pilot, app, "plan")
            content = app.tab_manager.get_current_content()
            assert isinstance(content, EditorTextArea)
            assert content.file_path == (tmp_path / "notas/2026/plan.md").resolve()

    async def test_already_open_file_is_focused_not_duplicated(self, tmp_path: Path):
        _touch(tmp_path, "plan.md", "otro.txt")
        app = VgNotebookApp(start_path=tmp_path / "plan.md")
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(tmp_path / "otro.txt")
            await settle(pilot, 3)
            tabs_before = len(app.query("EditorTabPane"))
            await _open_with_palette(pilot, app, "plan")
            assert len(app.query("EditorTabPane")) == tabs_before
            content = app.tab_manager.get_current_content()
            assert isinstance(content, EditorTextArea)
            assert content.file_path == (tmp_path / "plan.md").resolve()

    async def test_escape_closes_without_opening(self, tmp_path: Path):
        _touch(tmp_path, "plan.md")
        app = VgNotebookApp()
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+o")
            await settle(pilot, 3)
            await pilot.press("escape")
            await settle(pilot, 3)
            assert not isinstance(app.screen, CommandPalette)
            assert app.tab_manager.get_current_content() is None
