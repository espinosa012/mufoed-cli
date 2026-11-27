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


# ------------------------------------------------- registro de ficheros abiertos


async def _save_untitled_as(app: VgNotebookApp, pilot, name: str, text: str = "nuevo") -> None:
    """Create an untitled tab with ``text`` and answer the filename prompt with ``name``."""
    from vg_notebook.ui.modals import FilenamePromptModal

    app.action_new_file()
    await _settle(pilot)
    editor = app.tab_manager.get_current_content()
    assert isinstance(editor, EditorTextArea)
    editor.insert(text)
    app.action_save_file()
    await _settle(pilot)
    modal = app.query_one(FilenamePromptModal)
    modal._callback(name)
    modal.remove()
    await _settle(pilot)


class TestRegistro:
    async def test_rapid_double_open_creates_one_tab(self, root: Path):
        target = root / "a.md"
        target.write_text("a\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            app._open_file_in_tab(target)  # before the first tab is mounted
            await _settle(pilot, 3)
            assert _tab_labels(app) == ["a.md"]

    async def test_reopen_after_save_as_activates_same_tab(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _save_untitled_as(app, pilot, "ideas")
            assert (root / "ideas.md").exists()
            assert _tab_labels(app) == ["ideas.md"]
            app._open_file_in_tab(root / "ideas.md")
            await _settle(pilot)
            assert _tab_labels(app) == ["ideas.md"]


class TestOpenPathsUnder:
    def _manager(self, paths: list[Path]):
        from vg_notebook.managers.tab_manager import TabManager

        manager = TabManager(app=None)  # type: ignore[arg-type]
        manager._open_files = {path: f"tab-{i}" for i, path in enumerate(paths)}
        return manager

    def test_file_directory_subdirectory_and_prefix(self, tmp_path: Path):
        docs = tmp_path / "docs"
        (docs / "sub").mkdir(parents=True)
        (tmp_path / "docs2").mkdir()
        a, b, c = docs / "a.md", docs / "sub" / "b.md", tmp_path / "docs2" / "c.md"
        manager = self._manager([a, b, c])
        assert manager.open_paths_under(a) == [a]
        assert sorted(manager.open_paths_under(docs)) == sorted([a, b])
        assert manager.open_paths_under(docs / "sub") == [b]
        assert manager.open_paths_under(tmp_path / "docs2") == [c]  # not docs/*

    def test_symlink_only_covers_the_link(self, tmp_path: Path):
        real = tmp_path / "proyecto"
        real.mkdir()
        inner = real / "x.md"
        inner.write_text("x", encoding="utf-8")
        link = tmp_path / "atajo"
        link.symlink_to(real)
        manager = self._manager([inner.resolve()])
        assert manager.open_paths_under(link) == []
        assert manager.open_paths_under(real) == [inner.resolve()]
