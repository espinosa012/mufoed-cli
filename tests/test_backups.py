"""backup-recovery: backups of unsaved text and recovery after an abnormal exit."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from conftest import settle
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.editor import EditorTextArea
from mufoed_cli.editors.csv_editor import CsvEditor
from mufoed_cli.managers import paths
from mufoed_cli.managers.backup_manager import BackupManager, pid_alive
from mufoed_cli.ui.modals import ConfirmModal, SaveDiscardCancelModal


def _dead_pid() -> int:
    """The pid of a process that has already ended."""
    done = subprocess.run(
        [sys.executable, "-c", "import os; print(os.getpid())"],
        check=True,
        capture_output=True,
        text=True,
    )
    pid = int(done.stdout)
    assert not pid_alive(pid)
    return pid


def _folder() -> Path:
    return paths.backup_dir()


def _files() -> list[Path]:
    return sorted(_folder().glob("*.json")) if _folder().is_dir() else []


def _orphan(key: str, path: Path | None, text: str, name: str = "x") -> None:
    BackupManager(_folder(), pid=_dead_pid()).write(key, path, name, text)


async def _wait(pilot, times: int = 8) -> None:
    for _ in range(times):
        await pilot.pause(0.03)


async def _until(pilot, check, times: int = 200) -> None:
    for _ in range(times):
        if check():
            return
        await pilot.pause(0.05)


async def _answer_recovery(pilot, app: MufoedCliApp, yes: bool) -> None:
    await _until(
        pilot,
        lambda: (
            isinstance(app.screen, ConfirmModal)
            and app.focused is not None
            and app.focused.id == "confirm-no"
        ),
    )
    assert isinstance(app.screen, ConfirmModal)
    assert "Recover" in app.screen.message
    await pilot.click("#confirm-yes" if yes else "#confirm-no")
    await _wait(pilot)


def _contents(app: MufoedCliApp):
    return {
        (d.file_path.name if d.file_path else d.display_name): d
        for d in app.tab_manager.documents()
    }


# ==================== BackupManager ====================


class TestBackupManager:
    def test_write_remove_clear(self, tmp_path: Path):
        manager = BackupManager(tmp_path / "b")
        manager.write("k1", tmp_path / "a.md", "a.md", "uno")
        manager.write("k2", None, "untitled-1", "dos")
        assert len(list((tmp_path / "b").glob("*.json"))) == 2
        manager.remove("k1")
        assert len(list((tmp_path / "b").glob("*.json"))) == 1
        manager.clear()
        assert list((tmp_path / "b").glob("*.json")) == []

    def test_orphans_only_of_dead_processes(self, tmp_path: Path):
        folder = tmp_path / "b"
        BackupManager(folder).write("own", None, "u", "mine")
        BackupManager(folder, pid=_dead_pid()).write("dead", tmp_path / "a.md", "a.md", "uno\n")
        alive = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            BackupManager(folder, pid=alive.pid).write("alive", None, "u", "busy")
            orphans = BackupManager(folder).orphans()
        finally:
            alive.kill()
            alive.wait()
        assert [(b.key, b.path, b.text) for b in orphans] == [("dead", tmp_path / "a.md", "uno\n")]
        BackupManager.discard(orphans)
        assert not orphans[0].file.exists()

    def test_malformed_files_are_ignored(self, tmp_path: Path):
        folder = tmp_path / "b"
        folder.mkdir()
        (folder / "1-a.json").write_text("{not json")
        (folder / "1-b.json").write_text(json.dumps(["list"]))
        (folder / "1-c.json").write_text(json.dumps({"name": "x", "text": 3, "pid": 1}))
        (folder / "1-d.json").write_text(json.dumps({"name": "x", "text": "t", "pid": True}))
        assert BackupManager(folder).orphans() == []

    def test_text_is_kept_verbatim(self, tmp_path: Path):
        folder = tmp_path / "b"
        BackupManager(folder, pid=_dead_pid()).write("k", None, "u", "ñ\r\n\ttab\n")
        assert BackupManager(folder).orphans()[0].text == "ñ\r\n\ttab\n"

    def test_pid_alive(self):
        assert pid_alive(os.getpid())
        assert not pid_alive(0)


# ==================== Backups while editing ====================


class TestBackupsWhileEditing:
    async def test_unsaved_text_is_backed_up_and_save_removes_it(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            app.backup_unsaved()
            assert _files() == []
            await pilot.press("x")
            await _wait(pilot)
            app.backup_unsaved()
            [file] = _files()
            data = json.loads(file.read_text())
            assert data["text"] == "xuno\n" and data["path"] == str(path)
            assert data["pid"] == os.getpid()
            assert path.read_text() == "uno\n"
            mtime = file.stat().st_mtime_ns
            app.backup_unsaved()  # Same text: not written again.
            assert file.stat().st_mtime_ns == mtime
            await pilot.press("ctrl+s")
            await _wait(pilot)
            app.backup_unsaved()
            assert _files() == []

    async def test_untitled_and_closed_tabs(self, tmp_path: Path):
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+n")
            await _wait(pilot)
            await pilot.press(*"borrador")
            await _wait(pilot)
            app.backup_unsaved()
            [file] = _files()
            data = json.loads(file.read_text())
            assert data["path"] is None and data["text"] == "borrador"
            assert data["name"].startswith("untitled-")
            await pilot.press("ctrl+w")
            await _until(pilot, lambda: isinstance(app.screen, SaveDiscardCancelModal))
            await pilot.click("#discard")
            await _wait(pilot)
            app.backup_unsaved()
            assert _files() == []

    async def test_read_only_has_no_backup(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            editor.insert("x")
            await _wait(pilot)
            editor.read_only = True
            app.backup_unsaved()
            assert _files() == []

    async def test_the_interval_runs_it(self, tmp_path: Path, monkeypatch):
        monkeypatch.setattr("mufoed_cli.app.BACKUP_SECONDS", 0.2)
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("x")
            await _until(pilot, lambda: bool(_files()))
            assert len(_files()) == 1

    async def test_normal_quit_leaves_nothing(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("x")
            await _wait(pilot)
            app.backup_unsaved()
            assert len(_files()) == 1
            await pilot.press("ctrl+q")
            await _until(pilot, lambda: isinstance(app.screen, SaveDiscardCancelModal))
            await pilot.click("#discard")
            await _wait(pilot)
        assert _files() == []
        assert path.read_text() == "uno\n"

    async def test_write_errors_are_reported_once(self, tmp_path: Path, monkeypatch):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes: list[str] = []
            monkeypatch.setattr(app, "notify", lambda m, **_k: notes.append(str(m)))

            def fail(*_a, **_k):
                raise OSError("read-only file system")

            monkeypatch.setattr(app.backups, "write", fail)
            await pilot.press("x")
            await _wait(pilot)
            app.backup_unsaved()
            await pilot.press("y")
            await _wait(pilot)
            app.backup_unsaved()
            assert notes == ["Cannot write backups: read-only file system"]


# ==================== Recovery ====================


class TestRecovery:
    async def test_recover_a_text_file(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        _orphan("k", path, "recuperado\n", "plan.md")
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=True)
            await _until(pilot, lambda: "plan.md" in _contents(app))
            editor = _contents(app)["plan.md"]
            assert isinstance(editor, EditorTextArea)
            assert editor.text == "recuperado\n" and editor.dirty
            assert path.read_text() == "uno\n"
            # Undo goes back to the version on disk.
            editor.undo()
            await _wait(pilot)
            assert editor.text == "uno\n"
            # The orphan is gone; the next backup is this instance's own.
            assert all(json.loads(f.read_text())["pid"] == os.getpid() for f in _files())

    async def test_recover_from_another_folder(self, tmp_path: Path):
        # The crashed instance ran in a/; the new one starts in b/ and still offers it.
        folder_a, folder_b = tmp_path / "a", tmp_path / "b"
        folder_a.mkdir()
        folder_b.mkdir()
        path = folder_a / "plan.md"
        path.write_text("uno\n")
        _orphan("k", path, "recuperado\n", "plan.md")
        app = MufoedCliApp(start_path=folder_b)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=True)
            await _until(pilot, lambda: "plan.md" in _contents(app))
            editor = _contents(app)["plan.md"]
            assert editor.file_path == path.resolve()
            assert editor.text_to_save() == "recuperado\n" and editor.dirty
            assert path.read_text() == "uno\n"
        assert not (folder_a / "backups").exists() and not (folder_b / "backups").exists()

    async def test_backups_never_go_to_the_working_directory(self, tmp_path: Path, monkeypatch):
        config = tmp_path / "config-home"
        monkeypatch.setenv("MUFOED_CLI_CONFIG_DIR", str(config))
        work = tmp_path / "work"
        work.mkdir()
        monkeypatch.chdir(work)
        path = work / "plan.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            editor = _contents(app)["plan.md"]
            assert isinstance(editor, EditorTextArea)
            editor.insert("nuevo ")
            await _wait(pilot)
            app.backup_unsaved()
            assert len(list((config / "backups").glob("*.json"))) == 1
            assert sorted(p.name for p in work.iterdir()) == ["plan.md"]
            assert path.read_text() == "uno\n"

    async def test_recover_a_csv_file(self, tmp_path: Path):
        path = tmp_path / "datos.csv"
        path.write_text("a,b\n1,2\n")
        _orphan("k", path, "a,b\n1,2\n3,4\n", "datos.csv")
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=True)
            await _until(pilot, lambda: "datos.csv" in _contents(app))
            editor = _contents(app)["datos.csv"]
            assert isinstance(editor, CsvEditor)
            assert editor.dirty and editor.text_to_save() == "a,b\n1,2\n3,4\n"
            assert path.read_text() == "a,b\n1,2\n"

    async def test_recover_untitled_and_deleted_files(self, tmp_path: Path):
        _orphan("u", None, "borrador", "untitled-1")
        gone = tmp_path / "borrado.md"
        _orphan("g", gone, "# Perdido\n", "borrado.md")
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=True)
            await _until(pilot, lambda: len(app.tab_manager.documents()) == 2)
            docs = app.tab_manager.documents()
            untitled = next(d for d in docs if d.file_path is None)
            deleted = next(d for d in docs if d.file_path is not None)
            assert isinstance(untitled, EditorTextArea) and untitled.text == "borrador"
            assert untitled.dirty
            assert isinstance(deleted, EditorTextArea) and deleted.text == "# Perdido\n"
            assert deleted.dirty and deleted.language == "markdown"
            assert not gone.exists()
            await pilot.press("ctrl+s")  # The active tab is the last one recovered.
            await _wait(pilot)
            assert gone.read_text() == "# Perdido\n"

    async def test_recover_into_a_tab_the_session_opened(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        first = MufoedCliApp(start_path=path)
        async with first.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+q")
            await _wait(pilot)
        _orphan("k", path, "recuperado\n", "plan.md")
        app = MufoedCliApp()  # No start path: the session reopens plan.md.
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=True)
            await _until(pilot, lambda: _contents(app)["plan.md"].dirty)
            assert len(app.tab_manager.documents()) == 1
            editor = _contents(app)["plan.md"]
            assert isinstance(editor, EditorTextArea) and editor.text == "recuperado\n"

    async def test_declining_discards_the_backups(self, tmp_path: Path):
        path = tmp_path / "plan.md"
        path.write_text("uno\n")
        _orphan("k", path, "recuperado\n", "plan.md")
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _answer_recovery(pilot, app, yes=False)
            await _until(pilot, lambda: _files() == [])
            assert _files() == []
            assert app.tab_manager.documents() == []

    async def test_no_question_without_orphans(self, tmp_path: Path):
        alive = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            BackupManager(_folder(), pid=alive.pid).write("k", None, "u", "otra instancia")
            app = MufoedCliApp(start_path=tmp_path)
            async with app.run_test() as pilot:
                await settle(pilot, 3)
                await _wait(pilot, 15)
                assert not isinstance(app.screen, ConfirmModal)
            assert len(_files()) == 1
        finally:
            alive.kill()
            alive.wait()
