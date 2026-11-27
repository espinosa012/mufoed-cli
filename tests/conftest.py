"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def isolated_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run every test inside its own temporary working directory.

    The app resolves ``config.json`` (and the default explorer root) relative to the
    current working directory, so this keeps tests from touching the repository.
    """
    monkeypatch.chdir(tmp_path)
    return tmp_path
