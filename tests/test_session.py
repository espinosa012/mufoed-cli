"""session-restore: session per root folder and recent files."""

from __future__ import annotations

import json
from pathlib import Path

from textual.command import CommandPalette

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers.config_manager import RECENT_FILES_LIMIT, ConfigManager
from vg_notebook.ui.commands import display_path
from vg_notebook.ui.modals import SaveDiscardCancelModal


def _write(root: Path, name: str, text: str) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


async def _wait(pilot, times: int = 8) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def _tab_names(app: VgNotebookApp) -> list[str]:
    return [
        pane.editor.file_path.name
        for pane in app.tab_manager.panes()
        if pane.editor is not None and pane.editor.file_path is not None
    ]


def _active_name(app: VgNotebookApp) -> str | None:
    content = app.tab_manager.get_current_content()
    return content.file_path.name if content is not None and content.file_path else None


# ==================== ConfigManager ====================


class TestConfig:
    def test_session_round_trip_and_validation(self, tmp_path: Path):
        config = ConfigManager(tmp_path / "config.json")
        config.set_session(
            tmp_path, [{"path": "/a.md", "cursor": [2, 1]}, {"path": "/b.csv", "cursor": None}], 1
        )
        again = ConfigManager(tmp_path / "config.json")
        assert again.session_for(tmp_path) == {
            "files": [{"path": "/a.md", "cursor": [2, 1]}, {"path": "/b.csv", "cursor": None}],
            "active": 1,
        }
        assert again.session_for(tmp_path / "other") is None

    def test_malformed_entries_are_dropped(self, tmp_path: Path):
        raw = {
            "sessions": {
                "/r": {
                    "files": [
                        {"path": "/ok.md", "cursor": [1, 2]},
                        {"path": 3},
                        "x",
                        {"path": "/bad-cursor.md", "cursor": [-1, "a"]},
                        {"path": "/bool.md", "cursor": [True, 1]},
                    ],
                    "active": 9,
                },
                "/broken": "nope",
            },
            "recent_files": ["/a", 4, "/b"],
        }
        (tmp_path / "config.json").write_text(json.dumps(raw))
        config = ConfigManager(tmp_path / "config.json")
        assert config.session_for(Path("/r")) == {
            "files": [
                {"path": "/ok.md", "cursor": [1, 2]},
                {"path": "/bad-cursor.md", "cursor": None},
                {"path": "/bool.md", "cursor": None},
            ],
            "active": 0,
        }
        assert config.session_for(Path("/broken")) is None
        assert config.recent_files == ["/a", "/b"]

    def test_recent_files_order_duplicates_and_limit(self, tmp_path: Path):
        config = ConfigManager(tmp_path / "config.json")
        for i in range(RECENT_FILES_LIMIT + 5):
            config.add_recent_file(Path(f"/f{i}"))
        config.add_recent_file(Path("/f10"))
        recent = config.recent_files
        assert len(recent) == RECENT_FILES_LIMIT
        assert recent[0] == "/f10"
        assert recent.count("/f10") == 1
        assert recent[1] == f"/f{RECENT_FILES_LIMIT + 4}"

    def test_display_path(self, tmp_path: Path):
        assert display_path(tmp_path / "a/b.md", tmp_path) == "a/b.md"
        assert display_path(Path.home() / "x.md", tmp_path / "zz").startswith("~/")


# ==================== Quit and restore ====================


async def _quit_with_session(tmp_path: Path) -> None:
    a = _write(tmp_path, "a.md", "uno\ndos\ntres tres\n")
    b = _write(tmp_path, "b.csv", "h1,h2\n1,2\n")
    app = VgNotebookApp(start_path=a)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        editor.cursor_location = (2, 1)
        app._open_file_in_tab(b)
        await _wait(pilot)
        await pilot.press("ctrl+q")
        await _wait(pilot)


class TestSession:
    async def test_quit_saves_and_start_restores(self, tmp_path: Path):
        await _quit_with_session(tmp_path)
        saved = ConfigManager().session_for(tmp_path)
        assert saved is not None
        assert [Path(f["path"]).name for f in saved["files"]] == ["a.md", "b.csv"]
        assert saved["files"][0]["cursor"] == [2, 1]
        assert saved["files"][1]["cursor"] is None
        assert saved["active"] == 1

        app = VgNotebookApp()
        async with app.run_test() as pilot:
            await _wait(pilot, 12)
            assert _tab_names(app) == ["a.md", "b.csv"]
            assert _active_name(app) == "b.csv"
            assert isinstance(app.tab_manager.get_current_content(), CsvEditor)
            app.tab_manager.focus_open_file(tmp_path / "a.md")
            await _wait(pilot)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            assert editor.cursor_location == (2, 1)

    async def test_deleted_files_are_skipped(self, tmp_path: Path):
        await _quit_with_session(tmp_path)
        (tmp_path / "a.md").unlink()
        app = VgNotebookApp()
        async with app.run_test() as pilot:
            await _wait(pilot, 12)
            assert _tab_names(app) == ["b.csv"]

    async def test_starting_with_a_file_opens_only_that(self, tmp_path: Path):
        await _quit_with_session(tmp_path)
        c = _write(tmp_path, "c.md", "c\n")
        app = VgNotebookApp(start_path=c)
        async with app.run_test() as pilot:
            await _wait(pilot, 12)
            assert _tab_names(app) == ["c.md"]

    async def test_other_root_has_its_own_session(self, tmp_path: Path):
        await _quit_with_session(tmp_path)
        other = tmp_path / "otro"
        other.mkdir()
        app = VgNotebookApp(start_path=other)
        async with app.run_test() as pilot:
            await _wait(pilot, 12)
            assert _tab_names(app) == []

    async def test_untitled_tabs_are_not_saved(self, tmp_path: Path):
        a = _write(tmp_path, "a.md", "x\n")
        app = VgNotebookApp(start_path=a)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+n")
            await _wait(pilot)
            await pilot.press("ctrl+q")
            await _wait(pilot)
        saved = ConfigManager().session_for(tmp_path)
        assert saved is not None
        assert [Path(f["path"]).name for f in saved["files"]] == ["a.md"]
        assert saved["active"] == 0

    async def test_cancelled_quit_saves_nothing(self, tmp_path: Path):
        a = _write(tmp_path, "a.md", "x\n")
        app = VgNotebookApp(start_path=a)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("y")
            await settle(pilot)
            await pilot.press("ctrl+q")
            await _wait(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.press("escape")
            await _wait(pilot)
            assert ConfigManager().session_for(tmp_path) is None

    async def test_quit_after_discarding_still_saves_the_tab(self, tmp_path: Path):
        a = _write(tmp_path, "a.md", "x\n")
        app = VgNotebookApp(start_path=a)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("y", "ctrl+q")
            await _wait(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.click("#discard")
            await _wait(pilot)
        saved = ConfigManager().session_for(tmp_path)
        assert saved is not None
        assert [Path(f["path"]).name for f in saved["files"]] == ["a.md"]


# ==================== Recent files ====================


class TestRecent:
    async def test_open_recent_lists_most_recent_first_and_opens(self, tmp_path: Path):
        a = _write(tmp_path, "a.md", "a\n")
        b = _write(tmp_path, "b.md", "b\n")
        app = VgNotebookApp(start_path=a)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(b)
            await _wait(pilot)
            assert app.config_manager.recent_files[:2] == [str(b), str(a)]
            await pilot.press("ctrl+w", "ctrl+w")
            await _wait(pilot)
            assert app.tab_manager.get_current_content() is None
            await app.run_action("open_recent")
            await _wait(pilot)
            assert isinstance(app.screen, CommandPalette)
            await pilot.press(*"a.md")
            for _ in range(50):
                await pilot.pause(0.05)
                if app.screen.query("Option"):
                    break
            await pilot.press("down", "enter")
            await _wait(pilot)
            assert _active_name(app) == "a.md"

    async def test_save_as_records_the_new_name(self, tmp_path: Path):
        from conftest import answer_filename

        app = VgNotebookApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+n", "x", "ctrl+s")
            await settle(pilot, 3)
            await answer_filename(pilot, "nuevo.md")
            await _wait(pilot)
            assert app.config_manager.recent_files[0] == str((tmp_path / "nuevo.md").resolve())

    async def test_no_recent_files(self, tmp_path: Path, monkeypatch):
        app = VgNotebookApp(start_path=tmp_path)
        notes: list[str] = []
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
            await app.run_action("open_recent")
            await _wait(pilot)
            assert notes == ["No recent files"]
            assert not isinstance(app.screen, CommandPalette)
