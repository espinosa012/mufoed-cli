"""git-operations: commit, push, pull, discard and file history (real repos in tmp_path)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from textual.command import CommandPalette

from conftest import modal_result, settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers import git
from vg_notebook.ui.commands import EditorCommandProvider, FileHistoryProvider
from vg_notebook.ui.modals import ConfirmModal, TextPromptModal
from vg_notebook.ui.widgets import AsciiDirectoryTree

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
    return done.stdout


def _configure(repo: Path) -> None:
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "commit.gpgsign", "false")


def _repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _configure(root)
    (root / "plan.md").write_text("uno\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root.resolve()


def _with_remote(tmp_path: Path) -> tuple[Path, Path]:
    """A repository with a bare ``origin`` that has its first commit."""
    repo = _repo(tmp_path / "work")
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(repo, "remote", "add", "origin", str(remote))
    _git(repo, "push", "-q", "-u", "origin", "main")
    return repo, remote.resolve()


def _log(repo: Path) -> list[str]:
    return _git(repo, "log", "--format=%s").splitlines()


async def _wait(pilot, times: int = 10) -> None:
    for _ in range(times):
        await pilot.pause(0.03)


async def _until(pilot, check, times: int = 200) -> None:
    for _ in range(times):
        if check():
            return
        await pilot.pause(0.05)


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


async def _answer_prompt(pilot, app: VgNotebookApp, text: str) -> None:
    """Wait for the TextPromptModal's input to have the focus, type ``text`` and Enter."""
    await _until(
        pilot,
        lambda: (
            isinstance(app.screen, TextPromptModal)
            and app.focused is not None
            and app.focused.id == "text-prompt-input"
        ),
    )
    assert isinstance(app.screen, TextPromptModal)
    await pilot.press(*["space" if char == " " else char for char in text], "enter")


async def _confirm(pilot, app: VgNotebookApp, yes: bool) -> None:
    # The dialog focuses "No" once mounted: only then are its buttons ready.
    await _until(
        pilot,
        lambda: (
            isinstance(app.screen, ConfirmModal)
            and app.focused is not None
            and app.focused.id == "confirm-no"
        ),
    )
    assert isinstance(app.screen, ConfirmModal)
    await pilot.click("#confirm-yes" if yes else "#confirm-no")
    await _wait(pilot)


def _text(app: VgNotebookApp) -> str:
    editor = app.tab_manager.get_current_content()
    assert isinstance(editor, EditorTextArea)
    return editor.text


# ==================== git.py ====================


@needs_git
class TestGitFunctions:
    def test_commit_all(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        (repo / "nuevo.md").write_text("n\n")
        result = git.commit_all(repo, "cambios")
        assert result.ok and result.output == _git(repo, "rev-parse", "--short", "HEAD").strip()
        assert _log(repo)[0] == "cambios"
        assert git.status(repo) == {}

    def test_commit_with_nothing_fails_with_a_reason(self, tmp_path: Path):
        result = git.commit_all(_repo(tmp_path), "nada")
        assert not result.ok and result.error

    def test_push_and_pull(self, tmp_path: Path):
        repo, remote = _with_remote(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        git.commit_all(repo, "local")
        assert git.push(repo).ok
        assert _git(remote, "log", "--format=%s", "main").splitlines()[0] == "local"
        other = tmp_path / "other"
        _git(tmp_path, "clone", "-q", str(remote), str(other))
        _configure(other)
        (other / "plan.md").write_text("tres\n")
        git.commit_all(other, "remoto")
        git.push(other)
        assert git.pull(repo).ok
        assert (repo / "plan.md").read_text() == "tres\n"

    def test_push_without_remote(self, tmp_path: Path):
        result = git.push(_repo(tmp_path))
        assert not result.ok and result.error

    def test_never_prompts(self, tmp_path: Path, monkeypatch):
        seen: dict = {}

        def fake_run(args, **kwargs):
            seen.update(kwargs)
            return subprocess.CompletedProcess(args, 0, b"", b"")

        monkeypatch.setattr("vg_notebook.managers.git.subprocess.run", fake_run)
        assert git.push(tmp_path).ok
        assert seen["env"]["GIT_TERMINAL_PROMPT"] == "0"
        assert seen["stdin"] is subprocess.DEVNULL

    def test_timeout(self, tmp_path: Path, monkeypatch):
        def slow(args, **_kwargs):
            raise subprocess.TimeoutExpired(args, 1)

        monkeypatch.setattr("vg_notebook.managers.git.subprocess.run", slow)
        result = git.pull(tmp_path)
        assert not result.ok and "timed out" in result.error

    def test_discard(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("roto\n")
        _git(repo, "add", "plan.md")
        assert git.discard(repo, repo / "plan.md").ok
        assert (repo / "plan.md").read_text() == "uno\n"
        assert git.status(repo) == {}

    def test_file_log_follows_renames(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        git.commit_all(repo, "segunda: con dos puntos")
        _git(repo, "mv", "plan.md", "notas.md")
        _git(repo, "commit", "-q", "-m", "renombrar")
        versions = git.file_log(repo, repo / "notas.md")
        assert [v.subject for v in versions] == ["renombrar", "segunda: con dos puntos", "init"]
        assert [v.path for v in versions] == ["notas.md", "plan.md", "plan.md"]
        assert git.show_version(repo, versions[-1]) == "uno\n"
        assert git.file_log(repo, repo / "nada.md") == []

    def test_show_version_keeps_crlf(self, tmp_path: Path):
        repo = _repo(tmp_path)
        _git(repo, "config", "core.autocrlf", "false")
        (repo / "win.txt").write_bytes(b"a\r\nb\r\n")
        git.commit_all(repo, "crlf")
        version = git.file_log(repo, repo / "win.txt")[0]
        assert git.show_version(repo, version) == "a\r\nb\r\n"

    def test_parse_log_skips_garbage(self):
        assert git.parse_log("") == []
        assert git.parse_log("\x1eonly-a-header\n") == []


# ==================== Text prompt ====================


class TestTextPrompt:
    async def test_answer_and_escape(self):
        assert await modal_result(TextPromptModal("Commit message"), "h", "i", "enter") == ["hi"]
        assert await modal_result(TextPromptModal("Commit message"), "escape") == [None]

    async def test_blank_stays_open(self):
        assert await modal_result(TextPromptModal("Commit message"), "space", "enter") == []


def test_palette_commands():
    actions = {action for _n, action, _h in EditorCommandProvider.COMMANDS}
    assert {
        "git_commit",
        "git_push",
        "git_pull",
        "git_discard",
        "git_file_history",
    } <= actions


def test_history_label():
    version = git.FileVersion("abcdef0123", "abcdef0", "2026-11-30", "notas", "plan.md")
    assert FileHistoryProvider.label(version) == "abcdef0 2026-11-30 notas"


# ==================== In the app ====================


@needs_git
class TestCommitInTheApp:
    async def test_commit(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test(size=(120, 30)) as pilot:
            await settle(pilot, 3)
            await _wait(pilot, 20)
            tree = app.query_one("#sidebar", AsciiDirectoryTree)
            await _until(pilot, lambda: tree.git_mark(repo / "plan.md") == "M")
            notes = _notes(app, monkeypatch)
            await app.run_action("git_commit")
            await _answer_prompt(pilot, app, "notas de hoy")
            await _until(pilot, lambda: bool(notes))
            short = _git(repo, "rev-parse", "--short", "HEAD").strip()
            assert notes == [f"Committed {short}: notas de hoy"]
            assert _log(repo)[0] == "notas de hoy"
            await _until(pilot, lambda: tree.git_mark(repo / "plan.md") is None)
            assert tree.git_mark(repo / "plan.md") is None

    async def test_escape_cancels(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await app.run_action("git_commit")
            await _until(pilot, lambda: isinstance(app.screen, TextPromptModal))
            await pilot.press("escape")
            await _wait(pilot)
            assert _log(repo) == ["init"]

    async def test_nothing_to_commit(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_commit")
            await _until(pilot, lambda: bool(notes))
            assert notes == ["Nothing to commit"]
            assert not isinstance(app.screen, TextPromptModal)

    async def test_unsaved_tab_asks_first(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "otro.md").write_text("x\n")
        app = VgNotebookApp(start_path=repo / "plan.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("z")
            await _until(pilot, lambda: app.tab_manager.get_current_content().dirty)
            await app.run_action("git_commit")
            await _confirm(pilot, app, yes=False)
            assert not isinstance(app.screen, TextPromptModal)
            assert _log(repo) == ["init"]
            # Answering yes commits what is on disk, not the unsaved edit.
            await app.run_action("git_commit")
            await _confirm(pilot, app, yes=True)
            await _answer_prompt(pilot, app, "otro")
            await _until(pilot, lambda: _log(repo)[0] == "otro")
            assert _git(repo, "show", "HEAD:plan.md") == "uno\n"

    async def test_not_a_repository(self, tmp_path: Path, monkeypatch):
        (tmp_path / "a.md").write_text("x\n")
        app = VgNotebookApp(start_path=tmp_path / "a.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            for action in ("git_commit", "git_push", "git_pull", "git_discard"):
                await app.run_action(action)
            await _wait(pilot)
            assert notes == ["Not in a git repository"] * 4


@needs_git
class TestRemoteInTheApp:
    async def test_push(self, tmp_path: Path, monkeypatch):
        repo, remote = _with_remote(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        git.commit_all(repo, "local")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_push")
            await _until(pilot, lambda: len(notes) == 2)
            assert notes == ["Pushing…", "Pushed"]
            assert _git(remote, "log", "--format=%s", "main").splitlines()[0] == "local"

    async def test_pull_reloads_the_open_tab(self, tmp_path: Path, monkeypatch):
        repo, remote = _with_remote(tmp_path)
        other = tmp_path / "other"
        _git(tmp_path, "clone", "-q", str(remote), str(other))
        _configure(other)
        (other / "plan.md").write_text("de fuera\n")
        git.commit_all(other, "remoto")
        git.push(other)
        app = VgNotebookApp(start_path=repo / "plan.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            assert _text(app) == "uno\n"
            notes = _notes(app, monkeypatch)
            await app.run_action("git_pull")
            await _until(pilot, lambda: _text(app) == "de fuera\n")
            assert notes[:2] == ["Pulling…", "Pulled"]
            assert _text(app) == "de fuera\n"

    async def test_push_error_is_shown(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            errors: list[tuple[str, str]] = []
            monkeypatch.setattr(
                app,
                "notify",
                lambda message, severity="information", **_kw: errors.append((message, severity)),
            )
            await app.run_action("git_push")
            await _until(pilot, lambda: len(errors) == 2)
            message, severity = errors[1]
            assert message.startswith("Push failed: ") and severity == "error"


@needs_git
class TestDiscardInTheApp:
    async def test_discard(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("roto\n")
        app = VgNotebookApp(start_path=repo / "plan.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            assert _text(app) == "roto\n"
            await app.run_action("git_discard")
            await _confirm(pilot, app, yes=True)
            await _until(pilot, lambda: _text(app) == "uno\n")
            assert (repo / "plan.md").read_text() == "uno\n"
            assert _text(app) == "uno\n"

    async def test_no_keeps_the_file(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("roto\n")
        app = VgNotebookApp(start_path=repo / "plan.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await app.run_action("git_discard")
            await _confirm(pilot, app, yes=False)
            assert (repo / "plan.md").read_text() == "roto\n"

    async def test_untracked_and_clean(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        (repo / "idea.md").write_text("n\n")
        app = VgNotebookApp(start_path=repo / "idea.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_discard")
            app._open_file_in_tab(repo / "plan.md")
            await _wait(pilot)
            await app.run_action("git_discard")
            await _wait(pilot)
            assert notes == ["idea.md is not tracked by git", "No changes in plan.md"]
            assert not isinstance(app.screen, ConfirmModal)


@needs_git
class TestHistoryInTheApp:
    async def test_restore_an_older_version(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "plan.md").write_text("dos\n")
        git.commit_all(repo, "segunda")
        head = _git(repo, "rev-parse", "HEAD")
        first = _git(repo, "rev-parse", "--short", "HEAD~1").strip()
        app = VgNotebookApp(start_path=repo / "plan.md")
        async with app.run_test(size=(120, 30)) as pilot:
            await settle(pilot, 3)
            await app.run_action("git_file_history")
            await _until(pilot, lambda: isinstance(app.screen, CommandPalette))
            await pilot.press(*first)
            await _until(pilot, lambda: bool(app.screen.query("Option")))
            await pilot.press("down", "enter")
            await _confirm(pilot, app, yes=True)
            await _until(pilot, lambda: _text(app) == "uno\n")
            assert (repo / "plan.md").read_text() == "uno\n"
            assert _text(app) == "uno\n"
            assert _git(repo, "rev-parse", "HEAD") == head
            assert git.status(repo).get(repo / "plan.md") == "M"

    async def test_no_history(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        (repo / "idea.md").write_text("n\n")
        app = VgNotebookApp(start_path=repo / "idea.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_file_history")
            await _wait(pilot)
            assert notes == ["No history for idea.md"]
            assert not isinstance(app.screen, CommandPalette)
