"""config.json lives in the user's configuration folder and is shared by instances."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import settle
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.managers import paths
from mufoed_cli.managers.config_manager import ConfigManager
from mufoed_cli.ui.widgets.ascii_directory_tree import AsciiDirectoryTree


@pytest.fixture
def config_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A configuration folder that does not exist yet and is not the working directory."""
    folder = tmp_path / "home" / ".config" / "mufoed-cli"
    monkeypatch.setenv(paths.ENV_VAR, str(folder))
    return folder


def test_first_setting_creates_the_folder(config_dir: Path, isolated_cwd: Path) -> None:
    ConfigManager().csv_delimiter = ";"

    data = json.loads((config_dir / "config.json").read_text())
    assert data["csv"]["delimiter"] == ";"
    assert not (isolated_cwd / "config.json").exists()


def test_config_in_working_directory_is_ignored(config_dir: Path, isolated_cwd: Path) -> None:
    local = isolated_cwd / "config.json"
    local.write_text('{"sidebar_width": 50}')

    config = ConfigManager()
    assert config.sidebar_width == 24
    config.csv_delimiter = "|"

    assert local.read_text() == '{"sidebar_width": 50}'


def test_sessions_of_two_folders(config_dir: Path, tmp_path: Path) -> None:
    first, second = ConfigManager(), ConfigManager()
    first.set_session(tmp_path / "a", [{"path": "/a/x.md", "cursor": [1, 2]}], 0)
    second.set_session(tmp_path / "b", [{"path": "/b/y.md", "cursor": None}], 0)

    fresh = ConfigManager()
    assert fresh.session_for(tmp_path / "a") is not None
    assert fresh.session_for(tmp_path / "b") is not None


def test_setting_of_another_instance_is_kept(config_dir: Path) -> None:
    first, second = ConfigManager(), ConfigManager()
    first.csv_delimiter = ";"
    second.sidebar_width = 40

    fresh = ConfigManager()
    assert fresh.csv_delimiter == ";"
    assert fresh.sidebar_width == 40
    # The instance that saved last also sees the other one's setting now.
    assert second.csv_delimiter == ";"


def test_recent_files_of_two_instances(config_dir: Path, tmp_path: Path) -> None:
    first, second = ConfigManager(), ConfigManager()
    first.add_recent_file(tmp_path / "x.md")
    second.add_recent_file(tmp_path / "y.md")

    assert ConfigManager().recent_files == [str(tmp_path / "y.md"), str(tmp_path / "x.md")]


def test_column_widths_of_two_instances(config_dir: Path) -> None:
    first, second = ConfigManager(), ConfigManager()
    first.set_column_widths("/a.csv", [3, 4])
    second.set_column_widths("/b.csv", [5])

    assert ConfigManager().column_widths == {"/a.csv": [3, 4], "/b.csv": [5]}


def test_corrupt_file_on_disk_saves_from_memory(config_dir: Path) -> None:
    config = ConfigManager()
    config.sidebar_width = 33
    (config_dir / "config.json").write_text("{roto")

    config.csv_delimiter = ";"

    data = json.loads((config_dir / "config.json").read_text())
    assert data["csv"]["delimiter"] == ";"
    assert data["sidebar_width"] == 33


def test_save_failure_keeps_running(config_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(self, *args, **kwargs):
        raise PermissionError("read-only home")

    monkeypatch.setattr(Path, "mkdir", refuse)
    config = ConfigManager()
    config.sidebar_width = 30
    assert config.sidebar_width == 30
    assert not (config_dir / "config.json").exists()


async def test_same_configuration_in_any_folder(config_dir: Path, tmp_path: Path) -> None:
    folder_a, folder_b = tmp_path / "a", tmp_path / "b"
    folder_a.mkdir()
    folder_b.mkdir()

    app = MufoedCliApp(start_path=folder_a)
    async with app.run_test() as pilot:
        app.config_manager.sidebar_width = 30
        await pilot.pause()

    app = MufoedCliApp(start_path=folder_b)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        assert app.query_one("#sidebar", AsciiDirectoryTree).outer_size.width == 30

    assert not (folder_a / "config.json").exists()
    assert not (folder_b / "config.json").exists()


# --- The user's theme ------------------------------------------------------------


async def test_edit_theme_creates_the_configuration_folder(
    config_dir: Path, isolated_cwd: Path
) -> None:
    app = MufoedCliApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        await app.run_action("edit_theme")
        await settle(pilot, 3)
        path = config_dir / "theme.json"
        assert "palette" in json.loads(path.read_text())
        assert app.tab_manager.editor_for_path(path.resolve()) is not None
    assert not (isolated_cwd / "theme.json").exists()


async def test_select_theme_creates_the_configuration_folder(
    config_dir: Path, isolated_cwd: Path
) -> None:
    from mufoed_cli.ui.commands import ThemeSelected

    app = MufoedCliApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        app.post_message(ThemeSelected("harbor"))
        await settle(pilot, 3)
    assert json.loads((config_dir / "theme.json").read_text()) == {"base": "harbor"}
    assert not (isolated_cwd / "theme.json").exists()


def test_theme_in_working_directory_is_ignored(config_dir: Path, isolated_cwd: Path) -> None:
    from mufoed_cli.theme.loader import ThemeLoader

    (isolated_cwd / "theme.json").write_text('{"base": "harbor"}')
    assert ThemeLoader().base_name == "dracula"
    assert ThemeLoader().user_theme_path == config_dir / "theme.json"


# --- The working folder stays as it was --------------------------------------------


def _listing(folder: Path) -> list[tuple[str, int, int]]:
    """Every entry under ``folder`` with its size and mtime."""
    return sorted(
        (str(p.relative_to(folder)), p.stat().st_size, p.stat().st_mtime_ns)
        for p in folder.rglob("*")
    )


async def test_a_session_leaves_the_working_folder_unchanged(
    config_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from mufoed_cli.ui.modals import SaveDiscardCancelModal

    project = tmp_path / "proyecto"
    project.mkdir()
    (project / "notas.md").write_text("uno\n")
    monkeypatch.chdir(project)
    before = _listing(project)

    app = MufoedCliApp()
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        app.query_one("#sidebar", AsciiDirectoryTree).focus()
        await pilot.press("down", "enter")
        await settle(pilot, 3)
        assert app.tab_manager.editor_for_path((project / "notas.md").resolve()) is not None
        await pilot.press("ctrl+right")
        await settle(pilot, 3)
        app.tab_manager.documents()[0].focus()
        await pilot.press("y")
        await settle(pilot)
        app.backup_unsaved()
        assert list((config_dir / "backups").glob("*.json"))
        await pilot.press("ctrl+q")
        await settle(pilot, 3)
        assert isinstance(app.screen, SaveDiscardCancelModal)
        await pilot.click("#discard")
        await settle(pilot, 3)

    assert _listing(project) == before
    saved = ConfigManager().session_for(project)
    assert saved is not None and [Path(f["path"]).name for f in saved["files"]] == ["notas.md"]
    assert not list((config_dir / "backups").glob("*.json"))
