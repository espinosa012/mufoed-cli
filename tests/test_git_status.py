"""git-status: git marks in the explorer and the "git diff" dialog (real repos in tmp_path)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.managers import git
from vg_notebook.ui.modals import DiffModal
from vg_notebook.ui.widgets import AsciiDirectoryTree

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _repo(root: Path) -> Path:
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "notas").mkdir()
    (root / "notas/plan.md").write_text("uno\ndos\n")
    (root / "otro.md").write_text("x\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root.resolve()


async def _wait(pilot, times: int = 10) -> None:
    for _ in range(times):
        await pilot.pause(0.03)


def _tree(app: VgNotebookApp) -> AsciiDirectoryTree:
    return app.query_one("#sidebar", AsciiDirectoryTree)


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


# ==================== Parsing (no git needed) ====================


class TestParse:
    def test_letters(self, tmp_path: Path):
        output = "\0".join(
            [
                " M a.md",
                "M  b.md",
                "A  c.md",
                "?? d e.md",
                "UU f.md",
                "AA g.md",
                " D gone.md",
                "MD half.md",
                "R  new.md",
                "old.md",
                "",
            ]
        )
        marks = {p.name: m for p, m in git.parse_status(output, tmp_path).items()}
        assert marks == {
            "a.md": "M",
            "b.md": "M",
            "c.md": "A",
            "d e.md": "?",
            "f.md": "U",
            "g.md": "U",
            "new.md": "R",
        }

    def test_missing_git(self, tmp_path: Path, monkeypatch):
        def boom(*_a, **_k):
            raise FileNotFoundError("git")

        monkeypatch.setattr("vg_notebook.managers.git.subprocess.run", boom)
        assert git.repo_root(tmp_path) is None
        assert git.status(tmp_path) == {}


# ==================== Real repositories ====================


@needs_git
class TestGitQueries:
    def test_status_and_root(self, tmp_path: Path):
        repo = _repo(tmp_path)
        assert git.repo_root(repo / "notas") == repo
        (repo / "notas/plan.md").write_text("uno\nDOS\n")
        (repo / "idea.md").write_text("nueva\n")
        assert git.status(repo) == {repo / "notas/plan.md": "M", repo / "idea.md": "?"}

    def test_no_repository(self, tmp_path: Path):
        assert git.repo_root(tmp_path) is None

    def test_diff_tracked_and_untracked(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "notas/plan.md").write_text("uno\nDOS\n")
        text = git.diff(repo, repo / "notas/plan.md")
        assert text is not None and "-dos" in text and "+DOS" in text
        (repo / "idea.md").write_text("nueva\n")
        untracked = git.diff(repo, repo / "idea.md")
        assert untracked is not None and "+nueva" in untracked
        assert git.diff(repo, repo / "otro.md") == ""


@needs_git
class TestExplorerMarks:
    async def test_marks_files_and_folders(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "notas/plan.md").write_text("cambio\n")
        (repo / "idea.md").write_text("nueva\n")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _wait(pilot, 20)
            tree = _tree(app)
            assert tree.git_mark(repo / "notas/plan.md") == "M"
            assert tree.git_mark(repo / "notas") == "•"
            assert tree.git_mark(repo / "idea.md") == "?"
            assert tree.git_mark(repo / "otro.md") is None
            node = next(c for c in tree.root.children if c.data.path.name == "idea.md")
            rendered = tree.render_label(node, tree.rich_style, tree.rich_style)
            assert rendered.plain.endswith("idea.md ?")

    async def test_saving_refreshes_the_marks(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = VgNotebookApp(start_path=repo)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            await _wait(pilot, 20)
            assert _tree(app).git_mark(repo / "otro.md") is None
            app._open_file_in_tab(repo / "otro.md")
            await _wait(pilot)
            await pilot.press("z", "ctrl+s")
            await _wait(pilot, 20)
            assert _tree(app).git_mark(repo / "otro.md") == "M"

    async def test_no_marks_outside_a_repository(self, tmp_path: Path):
        (tmp_path / "a.md").write_text("x\n")
        app = VgNotebookApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await _wait(pilot)
            assert _tree(app).git_status == {}


@needs_git
class TestDiffDialog:
    async def test_diff_dialog_and_escape(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "notas/plan.md").write_text("uno\nDOS\n")
        app = VgNotebookApp(start_path=repo)
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(repo / "notas/plan.md")
            await _wait(pilot)
            await app.run_action("git_diff")
            await _wait(pilot)
            screen = app.screen
            assert isinstance(screen, DiffModal)
            assert "-dos" in screen.text and "+DOS" in screen.text
            await pilot.press("escape")
            await _wait(pilot)
            assert not isinstance(app.screen, DiffModal)

    async def test_no_changes(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        app = VgNotebookApp(start_path=repo)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(repo / "otro.md")
            await _wait(pilot)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_diff")
            await _wait(pilot)
            assert notes == ["No changes in otro.md"]
            assert not isinstance(app.screen, DiffModal)

    async def test_not_a_repository(self, tmp_path: Path, monkeypatch):
        (tmp_path / "a.md").write_text("x\n")
        app = VgNotebookApp(start_path=tmp_path / "a.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_diff")
            await _wait(pilot)
            assert notes == ["Not in a git repository"]
