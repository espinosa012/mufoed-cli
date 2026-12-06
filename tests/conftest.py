"""Shared pytest fixtures."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def isolated_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run every test inside its own temporary working directory.

    The default explorer root is the working directory, and the configuration folder
    (``config.json``, ``theme.json``, ``backups/``) is pointed at the same temporary
    folder, so tests never touch the repository or the real ``~/.config/mufoed-cli``.
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MUFOED_CLI_CONFIG_DIR", str(tmp_path))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    return tmp_path


@pytest.fixture(autouse=True)
def forbid_real_trash(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never send files to the user's real trash from the test suite.

    Tests that exercise deletion replace ``FileManager.trash`` explicitly.
    """
    import send2trash

    def _refuse(path) -> None:
        raise AssertionError(f"test tried to use the real system trash for {path}")

    monkeypatch.setattr(send2trash, "send2trash", _refuse)


async def settle(pilot, times: int = 2) -> None:
    """Let queued messages, workers and screen changes run."""
    for _ in range(times):
        await pilot.pause()


@pytest.fixture(autouse=True)
def _pdf_in_this_process(monkeypatch):
    """Read PDFs in the test process, so tests can fake ``pdfplumber`` / ``extract_pdf_text``.

    ``tests/test_large_files.py`` checks the real reader process with
    ``file_manager.extract_pdf_text_in_process``.
    """
    from mufoed_cli.managers.file_manager import FileManager

    monkeypatch.setattr(
        FileManager,
        "extract_pdf_text_isolated",
        staticmethod(lambda path: FileManager.extract_pdf_text(path)),
    )


async def wait_workers(pilot, group: str, *, timeout: float = 10.0) -> None:
    """Wait until the app's workers of ``group`` finish (never all workers: the explorer's
    ``DirectoryTree`` keeps a loader worker running for the app's whole life)."""
    workers = [w for w in pilot.app.workers if w.group == group]
    await asyncio.wait_for(asyncio.gather(*(w.wait() for w in workers)), timeout)
    await settle(pilot)


async def modal_result(modal, *keys: str, click: str | None = None):
    """Push ``modal`` in a bare App, press ``keys`` / click ``click`` and return its result."""
    from textual.app import App

    results: list = []
    app = App()
    async with app.run_test() as pilot:
        app.push_screen(modal, results.append)
        await settle(pilot)
        if click is not None:
            await pilot.click(click)
        if keys:
            await pilot.press(*keys)
        await settle(pilot)
    return results


async def answer_filename(pilot, name: str) -> None:
    """Type ``name`` into the open filename prompt and press Enter."""
    from mufoed_cli.ui.modals import FilenamePromptModal

    screen = pilot.app.screen
    assert isinstance(screen, FilenamePromptModal), f"expected filename prompt, got {screen!r}"
    screen.query_one("#filename-input").value = name
    await pilot.press("enter")
    await settle(pilot, 3)


async def answer_settings(pilot, raw: str) -> None:
    """Type ``raw`` into the open settings dialog and press Enter."""
    from textual.widgets import Input

    from mufoed_cli.ui.modals import SettingsModal

    screen = pilot.app.screen
    assert isinstance(screen, SettingsModal), f"expected settings, got {screen!r}"
    screen.query_one("#csv-delimiter", Input).value = raw
    await pilot.press("enter")
    await settle(pilot, 2)
