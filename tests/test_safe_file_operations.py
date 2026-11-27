"""Scenario tests for openspec change safe-file-operations.

Each test names the spec requirement / scenario it covers
(openspec/changes/safe-file-operations/specs/...). The system trash is never
touched: tests replace ``FileManager.trash``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from textual.widgets import TabbedContent

from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers import atomic_write as aw
from vg_notebook.managers.config_manager import ConfigManager

# ------------------------------------------------------------------ helpers


def _tab_labels(app: VgNotebookApp) -> list[str]:
    tabs = app.query_one("#main-tabs", TabbedContent)
    return [str(tab.label) for tab in tabs.query("ContentTab")]


async def _settle(pilot, times: int = 2) -> None:
    for _ in range(times):
        await pilot.pause()


def _capture_notifications(app: VgNotebookApp, monkeypatch) -> list[str]:
    messages: list[str] = []
    original = app.notify

    def notify(message, *args, **kwargs):
        messages.append(str(message))
        return original(message, *args, **kwargs)

    monkeypatch.setattr(app, "notify", notify)
    return messages


@pytest.fixture
def root(tmp_path: Path) -> Path:
    folder = tmp_path / "root"
    folder.mkdir()
    return folder


# ------------------------------------------------------- escritura atómica


class TestEscrituraAtomica:
    async def test_failure_while_saving_keeps_file_and_dirty_marker(self, root: Path, monkeypatch):
        target = root / "a.md"
        target.write_text("original\n", encoding="utf-8")
        app = VgNotebookApp(start_path=target)
        async with app.run_test() as pilot:
            await _settle(pilot)
            messages = _capture_notifications(app, monkeypatch)
            await pilot.press("x")
            await pilot.pause()

            def fail_fsync(fd):
                raise OSError("disk full")

            monkeypatch.setattr(aw.os, "fsync", fail_fsync)
            await pilot.press("ctrl+s")
            await _settle(pilot)
            assert target.read_text(encoding="utf-8") == "original\n"
            assert any(m.startswith("Save failed") for m in messages)
            assert _tab_labels(app) == ["a.md*"]

    def test_config_save_failure_keeps_previous_file(self, tmp_path: Path, monkeypatch):
        config_path = tmp_path / "config.json"
        manager = ConfigManager(config_path)
        manager.sidebar_width = 30
        before = config_path.read_bytes()

        def fail_replace(src, dst):
            raise OSError("cannot replace")

        monkeypatch.setattr(aw.os, "replace", fail_replace)
        manager.sidebar_width = 40  # must not raise

        assert config_path.read_bytes() == before
        assert json.loads(before)["sidebar_width"] == 30
        assert manager.sidebar_width == 40  # in-memory value is kept

    async def test_save_through_symlink_keeps_link(self, root: Path):
        real_dir = root / "real"
        real_dir.mkdir()
        real = real_dir / "nota.md"
        real.write_text("antes\n", encoding="utf-8")
        link = root / "nota.md"
        link.symlink_to(real)
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(link)
            await _settle(pilot)
            editor = app.query_one(EditorTextArea)
            editor.insert("x")
            await pilot.press("ctrl+s")
            await _settle(pilot)
        assert link.is_symlink()
        assert real.read_text(encoding="utf-8").startswith("x")
