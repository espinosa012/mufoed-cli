"""external-changes: open files changed or deleted on disk by something else."""

from __future__ import annotations

import os
import time
from pathlib import Path

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.ui.modals import ConfirmModal


async def _wait(pilot, times: int = 8) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def _external_write(path: Path, text: str) -> None:
    """Write as another program would, with a modification time that surely differs."""
    path.write_text(text)
    later = time.time() + 5
    os.utime(path, (later, later))


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


def test_disk_signature(tmp_path: Path):
    path = tmp_path / "a.md"
    assert FileManager.disk_signature(path) is None
    path.write_text("abc")
    signature = FileManager.disk_signature(path)
    assert signature is not None and signature[1] == 3


async def test_clean_tab_reloads_and_keeps_the_cursor(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.md"
    path.write_text("uno\ndos\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        editor.cursor_location = (1, 2)
        _external_write(path, "nuevo\ntexto\nmás\n")
        app.check_disk_changes()
        await _wait(pilot)
        new = app.tab_manager.get_current_content()
        assert isinstance(new, EditorTextArea)
        assert new.text == "nuevo\ntexto\nmás\n"
        assert new.cursor_location == (1, 2)
        assert not new.dirty
        assert notes == ["Reloaded a.md (changed on disk)"]
        assert app.focused is new


async def test_own_save_is_not_an_external_change(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x", "ctrl+s")
        await _wait(pilot)
        notes = _notes(app, monkeypatch)
        app.check_disk_changes()
        await _wait(pilot)
        assert notes == []
        assert not isinstance(app.screen, ConfirmModal)


async def test_dirty_tab_asks_no_keeps_and_does_not_ask_again(tmp_path: Path):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x")
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea) and editor.dirty
        _external_write(path, "de fuera\n")
        app.check_disk_changes()
        await _wait(pilot)
        assert isinstance(app.screen, ConfirmModal)
        await pilot.click("#confirm-no")
        await _wait(pilot)
        assert app.tab_manager.get_current_content() is editor
        assert editor.text == "xuno\n" and editor.dirty
        app.check_disk_changes()
        await _wait(pilot)
        assert not isinstance(app.screen, ConfirmModal)
        # Saving writes the app's version.
        await pilot.press("ctrl+s")
        await _wait(pilot)
        assert path.read_text() == "xuno\n"


async def test_dirty_tab_yes_reloads(tmp_path: Path):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x")
        _external_write(path, "de fuera\n")
        app.check_disk_changes()
        await _wait(pilot)
        await pilot.click("#confirm-yes")
        await _wait(pilot)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        assert editor.text == "de fuera\n" and not editor.dirty


async def test_deleted_on_disk_warns_once_and_save_recreates(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        path.unlink()
        app.check_disk_changes()
        app.check_disk_changes()
        await _wait(pilot)
        assert notes == ["a.md was deleted on disk"]
        assert app.tab_manager.get_current_content() is not None
        await pilot.press("ctrl+s")
        await _wait(pilot)
        assert path.read_text() == "uno\n"


async def test_csv_reloads(tmp_path: Path):
    path = tmp_path / "b.csv"
    path.write_text("h1,h2\n1,2\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        _external_write(path, "h1,h2\n1,2\n3,4\n")
        app.check_disk_changes()
        await _wait(pilot)
        content = app.tab_manager.get_current_content()
        assert isinstance(content, CsvEditor)
        assert content.data == [["1", "2"], ["3", "4"]]
        assert len(app.tab_manager.panes()) == 1


async def test_moved_files_are_still_watched(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        app._open_file_in_tab(path)
        await _wait(pilot)
        app._prompt_move(path)
        await _wait(pilot)
        app.screen.query_one("#filename-input").value = "b.md"
        await pilot.press("enter")
        await _wait(pilot)
        notes = _notes(app, monkeypatch)
        moved = tmp_path / "b.md"
        app.check_disk_changes()
        await _wait(pilot)
        assert notes == []
        _external_write(moved, "otro\n")
        app.check_disk_changes()
        await _wait(pilot)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        assert editor.text == "otro\n"
        assert notes == ["Reloaded b.md (changed on disk)"]


async def test_closed_tabs_are_forgotten(tmp_path: Path, monkeypatch):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+w")
        await _wait(pilot)
        notes = _notes(app, monkeypatch)
        _external_write(path, "otro\n")
        app.check_disk_changes()
        await _wait(pilot)
        assert notes == []
        assert app._disk_signatures == {}
