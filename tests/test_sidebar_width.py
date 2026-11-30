"""sidebar-width-keys: Ctrl+Left/Right resize the explorer and the width is saved."""

from __future__ import annotations

from pathlib import Path

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.managers.config_manager import ConfigManager
from vg_notebook.ui.widgets import AsciiDirectoryTree


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def _tree(app: VgNotebookApp) -> AsciiDirectoryTree:
    return app.query_one("#sidebar", AsciiDirectoryTree)


async def test_widen_saves_and_restores(tmp_path: Path):
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        tree = _tree(app)
        tree.focus()
        start = tree.outer_size.width
        await pilot.press("ctrl+right", "ctrl+right")
        await _wait(pilot)
        assert tree.outer_size.width == start + 4
        assert ConfigManager().sidebar_width == start + 4
    again = VgNotebookApp(start_path=tmp_path)
    async with again.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        assert _tree(again).outer_size.width == start + 4


async def test_limits(tmp_path: Path):
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        tree = _tree(app)
        tree.focus()
        for _ in range(40):
            await pilot.press("ctrl+left")
        await _wait(pilot)
        assert tree.outer_size.width == AsciiDirectoryTree.MIN_WIDTH
        for _ in range(40):
            await pilot.press("ctrl+right")
        await _wait(pilot)
        assert tree.outer_size.width == AsciiDirectoryTree.MAX_WIDTH
        assert ConfigManager().sidebar_width == AsciiDirectoryTree.MAX_WIDTH


async def test_does_not_touch_the_filter(tmp_path: Path):
    (tmp_path / "plan.md").write_text("x")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        tree = _tree(app)
        tree.focus()
        await pilot.press(*"pl", "ctrl+right")
        await _wait(pilot)
        assert tree.filter_text == "pl"
