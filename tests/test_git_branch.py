"""git-branch-status: branch in the status bar and the "git changes" list."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from textual.command import CommandList, CommandPalette
from textual.widgets import Static

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.managers import git
from vg_notebook.ui.commands import EditorCommandProvider, git_changes_provider
from vg_notebook.ui.status import branch_status

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
    return done.stdout


def _repo(root: Path, *, commit: bool = True) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "notas").mkdir()
    (root / "notas/plan.md").write_text("uno\n")
    (root / "otro.md").write_text("x\n")
    if commit:
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "init")
    return root.resolve()


def _status(app: VgNotebookApp) -> str:
    return str(app.query_one("#status-bar", Static).render())


async def _until(pilot, check, times: int = 200) -> None:
    for _ in range(times):
        if check():
            return
        await pilot.pause(0.05)


async def _wait(pilot, times: int = 10) -> None:
    for _ in range(times):
        await pilot.pause(0.03)


# ==================== Parsing and text ====================


class TestParseBranch:
    def test_with_upstream(self):
        output = (
            "# branch.oid 0123456789abcdef\n# branch.head main\n"
            "# branch.upstream origin/main\n# branch.ab +2 -1\n1 .M N... x\n"
        )
        assert git.parse_branch(output) == git.BranchInfo("main", "0123456789abcdef", 2, 1)

    def test_without_upstream_detached_and_initial(self):
        assert git.parse_branch("# branch.oid abc\n# branch.head dev\n") == git.BranchInfo(
            "dev", "abc"
        )
        assert git.parse_branch("# branch.oid abc\n# branch.head (detached)\n") == (
            git.BranchInfo(None, "abc")
        )
        assert git.parse_branch("# branch.oid (initial)\n# branch.head main\n") == (
            git.BranchInfo("main", None)
        )
        assert git.parse_branch("") is None

    def test_text(self):
        assert branch_status(git.BranchInfo("main", "abc")) == "git: main"
        assert branch_status(git.BranchInfo("main", "abc", 2, 1)) == "git: main ↑2 ↓1"
        assert branch_status(git.BranchInfo("main", "abc", 0, 3)) == "git: main ↓3"
        assert branch_status(git.BranchInfo("main", None)) == "git: main (no commits)"
        assert branch_status(git.BranchInfo(None, "a1b2c3d4e5f6")) == "git: (a1b2c3d)"

    def test_palette_command(self):
        assert ("git changes", "git_changes") in [
            (n, a) for n, a, _h in EditorCommandProvider.COMMANDS
        ]

    def test_changes_labels(self, tmp_path: Path):
        provider = git_changes_provider([(tmp_path / "a/b.md", "M")], tmp_path)
        assert provider.label(provider, tmp_path / "a/b.md", "M")  # type: ignore[arg-type] == "M a/b.md"


@needs_git
class TestBranchInfo:
    def test_real_repository(self, tmp_path: Path):
        repo = _repo(tmp_path / "work")
        assert git.branch_info(repo) == git.BranchInfo(
            "main", _git(repo, "rev-parse", "HEAD").strip()
        )
        remote = tmp_path / "remote.git"
        _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
        _git(repo, "remote", "add", "origin", str(remote))
        _git(repo, "push", "-q", "-u", "origin", "main")
        (repo / "otro.md").write_text("y\n")
        git.commit_all(repo, "local")
        info = git.branch_info(repo)
        assert info is not None and (info.ahead, info.behind) == (1, 0)

    def test_no_commits_and_detached(self, tmp_path: Path):
        empty = _repo(tmp_path / "empty", commit=False)
        assert git.branch_info(empty) == git.BranchInfo("main", None)
        repo = _repo(tmp_path / "work")
        _git(repo, "checkout", "-q", "--detach")
        info = git.branch_info(repo)
        assert info is not None and info.name is None and info.commit


# ==================== In the app ====================


@needs_git
class TestStatusBar:
    async def test_branch_shown_and_updated_by_a_commit(self, tmp_path: Path):
        repo = _repo(tmp_path / "work")
        remote = tmp_path / "remote.git"
        _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
        _git(repo, "remote", "add", "origin", str(remote))
        _git(repo, "push", "-q", "-u", "origin", "main")
        app = VgNotebookApp(start_path=repo / "otro.md")
        async with app.run_test(size=(120, 30)) as pilot:
            await settle(pilot, 3)
            await _until(pilot, lambda: _status(app).endswith("| git: main"))
            assert _status(app) == "Ln 1, Col 1 | Markdown | git: main"
            await pilot.press("z", "ctrl+s")
            await _wait(pilot)
            git.commit_all(repo, "local")
            app.refresh_git_status()
            await _until(pilot, lambda: _status(app).endswith("git: main ↑1"))
            assert _status(app).endswith("| git: main ↑1")
            # The cursor still updates its part of the bar.
            await pilot.press("right")
            await _wait(pilot)
            assert _status(app) == "Ln 1, Col 3 | Markdown | git: main ↑1"

    async def test_without_tabs(self, tmp_path: Path):
        repo = _repo(tmp_path / "work")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _until(pilot, lambda: _status(app) == "git: main")
            assert _status(app) == "git: main"

    async def test_outside_a_repository(self, tmp_path: Path):
        (tmp_path / "a.md").write_text("x\n")
        app = VgNotebookApp(start_path=tmp_path / "a.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _wait(pilot, 15)
            assert "git:" not in _status(app)


@needs_git
class TestGitChanges:
    async def test_open_a_changed_file(self, tmp_path: Path):
        repo = _repo(tmp_path / "work")
        (repo / "notas/plan.md").write_text("dos\n")
        (repo / "nuevo.md").write_text("n\n")
        (repo / "otro.md").unlink()  # Deleted: not listed.
        app = VgNotebookApp(start_path=repo)
        async with app.run_test(size=(120, 30)) as pilot:
            await settle(pilot, 3)
            await app.run_action("git_changes")
            await _until(pilot, lambda: isinstance(app.screen, CommandPalette))
            await _until(pilot, lambda: bool(app.screen.query(CommandList)))
            commands = app.screen.query_one(CommandList)
            await _until(pilot, lambda: commands.option_count >= 2)
            shown = [
                str(commands.get_option_at_index(i).prompt) for i in range(commands.option_count)
            ]
            assert any("? nuevo.md" in text for text in shown)
            assert any("M notas/plan.md" in text for text in shown)
            assert not any("otro.md" in text for text in shown)
            await pilot.press(*"plan")
            await _wait(pilot)
            await pilot.press("down", "enter")
            await _until(pilot, lambda: app.tab_manager.get_current_content() is not None)
            content = app.tab_manager.get_current_content()
            assert content is not None and content.file_path == repo / "notas/plan.md"

    async def test_no_changes_and_no_repository(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path / "work")
        notes: list[str] = []
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            monkeypatch.setattr(app, "notify", lambda m, **_k: notes.append(str(m)))
            await app.run_action("git_changes")
            await _wait(pilot)
            assert not isinstance(app.screen, CommandPalette)
        (tmp_path / "plain").mkdir()
        other = VgNotebookApp(start_path=tmp_path / "plain")
        async with other.run_test() as pilot:
            await settle(pilot, 3)
            monkeypatch.setattr(other, "notify", lambda m, **_k: notes.append(str(m)))
            await other.run_action("git_changes")
            await _wait(pilot)
        assert notes == ["No changes", "Not in a git repository"]
