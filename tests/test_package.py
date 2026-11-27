"""Smoke tests for the vg_notebook package layout."""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path

import pytest

import vg_notebook
from vg_notebook.theme.loader import ThemeLoader


def _all_module_names() -> list[str]:
    names = [vg_notebook.__name__]
    for info in pkgutil.walk_packages(vg_notebook.__path__, prefix=f"{vg_notebook.__name__}."):
        names.append(info.name)
    return names


@pytest.mark.parametrize("module_name", _all_module_names())
def test_every_module_imports(module_name: str) -> None:
    importlib.import_module(module_name)


def test_main_module_does_not_launch_app_on_import() -> None:
    module = importlib.import_module("vg_notebook.__main__")
    assert callable(module.main)


def test_package_exposes_version() -> None:
    assert isinstance(vg_notebook.__version__, str)


def test_default_theme_file_is_packaged() -> None:
    theme_path = ThemeLoader().theme_path
    assert theme_path is not None
    assert theme_path.exists()
    assert theme_path.parts[-3:] == ("vg_notebook", "theme", "theme.json")
    assert Path(theme_path).read_text(encoding="utf-8").strip().startswith("{")
