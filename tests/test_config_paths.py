"""Where the configuration folder is (``managers/paths.py``)."""

from __future__ import annotations

from pathlib import Path

import pytest

from mufoed_cli.managers import paths


@pytest.fixture
def no_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """No configuration variables, and a fake home folder."""
    monkeypatch.delenv(paths.ENV_VAR, raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    return home


def test_default_is_dot_config(no_env: Path) -> None:
    assert paths.config_dir() == no_env / ".config" / "mufoed-cli"


def test_xdg_config_home(no_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "/tmp/xdg")
    assert paths.config_dir() == Path("/tmp/xdg/mufoed-cli")


def test_relative_xdg_is_ignored(no_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "config")
    assert paths.config_dir() == no_env / ".config" / "mufoed-cli"


def test_empty_variables_are_ignored(no_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(paths.ENV_VAR, "")
    monkeypatch.setenv("XDG_CONFIG_HOME", "")
    assert paths.config_dir() == no_env / ".config" / "mufoed-cli"


def test_own_variable_wins_over_xdg(no_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "/tmp/xdg")
    monkeypatch.setenv(paths.ENV_VAR, "/tmp/vgc")
    assert paths.config_dir() == Path("/tmp/vgc")
    assert paths.config_file() == Path("/tmp/vgc/config.json")
    assert paths.user_theme_file() == Path("/tmp/vgc/theme.json")
    assert paths.backup_dir() == Path("/tmp/vgc/backups")


def test_own_variable_expands_home(no_env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(paths.ENV_VAR, "~/vgc")
    assert paths.config_dir() == no_env / "vgc"


def test_working_directory_does_not_matter(
    no_env: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = paths.config_dir()
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    assert paths.config_dir() == first


def test_resolving_creates_nothing(no_env: Path) -> None:
    paths.config_file()
    paths.user_theme_file()
    paths.backup_dir()
    assert not no_env.exists()


def test_ensure_parent(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "config.json"
    paths.ensure_parent(target)
    assert target.parent.is_dir()
    assert not target.exists()
