"""Guards that the test suite never writes into the repository."""

from __future__ import annotations

from pathlib import Path

from conftest import REPO_ROOT
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.ui.modals import SettingsModal


def _snapshot(path: Path) -> tuple[bool, float | None, bytes | None]:
    if not path.exists():
        return False, None, None
    return True, path.stat().st_mtime, path.read_bytes()


def test_cwd_is_a_temporary_directory(isolated_cwd: Path) -> None:
    assert Path.cwd() == isolated_cwd
    assert not Path.cwd().is_relative_to(REPO_ROOT)


async def test_saving_settings_does_not_touch_repo_config(isolated_cwd: Path) -> None:
    repo_config = REPO_ROOT / "config.json"
    before = _snapshot(repo_config)

    app = MufoedCliApp(start_path=isolated_cwd)
    async with app.run_test() as pilot:
        app.action_open_settings()
        await pilot.pause()
        assert isinstance(app.screen, SettingsModal)
        from conftest import answer_settings

        await answer_settings(pilot, "|")
        assert app.config_manager.csv_delimiter == "|"

    assert _snapshot(repo_config) == before
    assert (isolated_cwd / "config.json").exists()


def test_config_folder_is_the_temporary_directory(isolated_cwd: Path) -> None:
    from mufoed_cli.managers import paths

    assert paths.config_dir() == isolated_cwd
    assert paths.config_file().is_relative_to(isolated_cwd)


async def test_saving_settings_does_not_touch_real_config_folder(isolated_cwd: Path) -> None:
    real_config = Path.home() / ".config" / "mufoed-cli" / "config.json"
    before = _snapshot(real_config)

    app = MufoedCliApp(start_path=isolated_cwd)
    async with app.run_test() as pilot:
        app.config_manager.sidebar_width = 31
        await pilot.pause()

    assert _snapshot(real_config) == before
