"""autosave: optional quiet saves of named, dirty, writable tabs."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers.backup_manager import BACKUP_FOLDER
from vg_notebook.managers.config_manager import ConfigManager


def _config(tmp_path: Path, seconds: object) -> None:
    (tmp_path / "config.json").write_text(json.dumps({"autosave_seconds": seconds}))


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


def test_config_values(tmp_path: Path):
    path = tmp_path / "config.json"
    assert ConfigManager(path).autosave_seconds == 0
    for raw, expected in [(5, 5), (1, 2), (0, 0), (-3, 0), ("5", 0), (True, 0)]:
        _config(tmp_path, raw)
        assert ConfigManager(path).autosave_seconds == expected, raw


async def test_saves_a_dirty_tab_quietly(tmp_path: Path, monkeypatch):
    _config(tmp_path, 5)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        await pilot.press("x")
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea) and editor.dirty
        app.autosave()
        await _wait(pilot)
        assert path.read_text() == "xuno\n"
        assert not editor.dirty
        assert notes == []
        # Its own save is not an external change.
        app.check_disk_changes()
        await _wait(pilot)
        assert notes == []


async def test_the_interval_runs_it(tmp_path: Path):
    _config(tmp_path, 2)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x")
        for _ in range(40):
            await pilot.pause(0.1)
            if path.read_text() == "xuno\n":
                break
        assert path.read_text() == "xuno\n"


async def test_disabled_by_default_and_untitled_tabs(tmp_path: Path):
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x", "ctrl+n", "y")
        await _wait(pilot)
        for _ in range(30):
            await pilot.pause(0.1)
        assert path.read_text() == "uno\n"
        app.autosave()  # Even when called directly, untitled tabs are skipped.
        await _wait(pilot)
        # Only the file itself and the app's config.json (recent files) exist. The backup
        # folder may too: backups (every BACKUP_SECONDS) are not autosave, and on a slow
        # runner the timer fires while this test waits.
        written = {p.name for p in tmp_path.iterdir()} - {BACKUP_FOLDER}
        assert written <= {"a.md", "config.json"}


async def test_read_only_is_skipped(tmp_path: Path):
    _config(tmp_path, 5)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        editor.insert("x")
        await _wait(pilot)  # The dirty state follows the Changed message.
        editor.read_only = True
        assert editor.dirty
        app.autosave()
        await _wait(pilot)
        assert path.read_text() == "uno\n"


async def test_changed_on_disk_is_not_overwritten(tmp_path: Path):
    _config(tmp_path, 5)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x")
        path.write_text("de fuera\n")
        later = time.time() + 5
        os.utime(path, (later, later))
        app.autosave()
        await _wait(pilot)
        assert path.read_text() == "de fuera\n"


async def test_not_while_a_dialog_is_open(tmp_path: Path):
    _config(tmp_path, 5)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("x", "ctrl+g")
        await _wait(pilot)
        app.autosave()
        await _wait(pilot)
        assert path.read_text() == "uno\n"


async def test_errors_are_reported(tmp_path: Path, monkeypatch):
    _config(tmp_path, 5)
    path = tmp_path / "a.md"
    path.write_text("uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        await pilot.press("x")

        def fail(*_args, **_kwargs):
            raise OSError("disk full")

        monkeypatch.setattr("vg_notebook.app.FileManager.save_document", fail)
        app.autosave()
        await _wait(pilot)
        assert notes == ["Save failed: disk full"]
