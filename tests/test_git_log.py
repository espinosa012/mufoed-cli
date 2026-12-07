"""git-history: log parsing, the history screen and the app commands (real repos in tmp_path)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from textual.app import App
from textual.coordinate import Coordinate
from textual.widgets import DataTable, Input, OptionList

from conftest import settle, wait_workers
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.managers import git
from mufoed_cli.ui.screens import DiffScreen, GitLogScreen
from mufoed_cli.ui.screens.git_log_screen import LOCAL_KEY

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")

RS, US = "\x1e", "\x1f"


def _git(repo: Path, *args: str, author: str = "Ana") -> None:
    env_args = ["-c", f"user.name={author}", "-c", f"user.email={author.lower()}@example.com"]
    subprocess.run(["git", *env_args, *args], cwd=repo, check=True, capture_output=True)


def _repo(root: Path) -> Path:
    """main: one → two (Luis) → Merge PR #12 (from idea: "idea (#7)"), tag v1; plus a branch."""
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "notas").mkdir()
    (root / "notas/plan.md").write_text("uno\ndos\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "one")
    _git(root, "checkout", "-q", "-b", "idea")
    (root / "idea.md").write_text("idea\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "idea (#7)")
    _git(root, "checkout", "-q", "main")
    (root / "notas/plan.md").write_text("uno\nDOS\n")
    _git(root, "commit", "-q", "-am", "two", author="Luis")
    _git(root, "merge", "-q", "--no-ff", "idea", "-m", "Merge pull request #12 from ana/idea")
    _git(root, "tag", "v1")
    _git(root, "checkout", "-q", "-b", "side")
    (root / "side.md").write_text("s\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "side work")
    _git(root, "checkout", "-q", "main")
    return root.resolve()


def _notes(app, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


# ==================== Parsing (no git needed) ====================


def _record(commit: str, parents: str = "", refs: str = "", subject: str = "s") -> str:
    fields = [commit, commit[:7], parents, "Ana", "a@x", "2026-12-06 10:00", "Ana", refs, subject]
    return RS + US.join(fields)


class TestParse:
    def test_graph_connectors_go_to_the_commit_above(self):
        output = "\n".join(
            [
                "*   " + _record("a" * 40, "b" * 40 + " " + "c" * 40, "HEAD -> main, tag: v1"),
                "\x1b[31m|\x1b[m\x1b[32m\\\x1b[m  ",
                "| * " + _record("c" * 40, "d" * 40),
                "* | " + _record("b" * 40, "d" * 40),
                "|/  ",
                "* " + _record("d" * 40),
                "",
            ]
        )
        entries = git.parse_graph_log(output)
        assert [e.short for e in entries] == ["aaaaaaa", "ccccccc", "bbbbbbb", "ddddddd"]
        assert [git.strip_ansi(line) for line in entries[0].graph] == ["*", "|\\"]
        assert entries[0].refs == ("HEAD -> main", "tag: v1")
        assert entries[0].is_merge and not entries[1].is_merge
        assert entries[3].parents == () and entries[3].graph == ("*",)

    def test_pull_requests(self):
        assert git.pull_request_number("Merge pull request #12 from ana/idea") == 12
        assert git.pull_request_number("Añade el índice (#7)") == 7
        assert git.pull_request_number("Arregla #7 del todo") is None

    def test_name_status(self):
        output = "\0".join(["M", "a.md", "A", "b.md", "D", "c.md", "R100", "old.md", "new.md", ""])
        files = git.parse_name_status(output)
        assert [(f.status, f.path, f.old_path) for f in files] == [
            ("M", "a.md", "a.md"),
            ("A", "b.md", "b.md"),
            ("D", "c.md", "c.md"),
            ("R", "new.md", "old.md"),
        ]

    def test_local_changes_keep_deletions(self):
        output = "\0".join([" M a.md", " D gone.md", "?? new.md", "R  b.md", "a0.md", ""])
        files = git.parse_changes(output)
        assert [(f.status, f.path) for f in files] == [
            ("M", "a.md"),
            ("R", "b.md"),
            ("D", "gone.md"),
            ("?", "new.md"),
        ]
        assert files[1].old_path == "a0.md"

    def test_decode_text(self):
        assert git.decode_text(b"hola\n") == "hola\n"
        assert git.decode_text(b"\x89PNG\0\0") is None
        assert git.decode_text(b"\xff\xfe") is None


# ==================== git.py with a real repository ====================


@needs_git
class TestRepository:
    def test_log_all_branches_and_current(self, tmp_path: Path):
        repo = _repo(tmp_path)
        subjects = [e.subject for e in git.log(repo)]
        assert "side work" in subjects
        assert subjects.index("Merge pull request #12 from ana/idea") < subjects.index("one")
        current = [e.subject for e in git.log(repo, all_branches=False)]
        assert "side work" not in current and current[-1] == "one"
        merge = next(e for e in git.log(repo) if e.is_merge)
        assert merge.pull_request == 12 and "tag: v1" in merge.refs
        assert {e.author for e in git.log(repo)} == {"Ana", "Luis"}

    def test_file_log_follows_the_file(self, tmp_path: Path):
        repo = _repo(tmp_path)
        entries = git.log(repo, path=repo / "notas/plan.md")
        assert [e.subject for e in entries] == ["two", "one"]

    def test_details_and_changed_files(self, tmp_path: Path):
        repo = _repo(tmp_path)
        entries = git.log(repo)
        merge = next(e for e in entries if e.is_merge)
        details = git.commit_details(repo, merge.commit)
        assert details is not None and details.author == "Ana" and len(details.parents) == 2
        assert details.message == "Merge pull request #12 from ana/idea"
        files = git.changed_files(repo, merge.commit, merge.parents[0])
        assert [(f.status, f.path) for f in files] == [("A", "idea.md")]
        root = entries[-1]
        assert [f.path for f in git.changed_files(repo, root.commit, None)] == ["notas/plan.md"]

    def test_rename_and_binary(self, tmp_path: Path):
        repo = _repo(tmp_path)
        _git(repo, "mv", "idea.md", "idea2.md")
        (repo / "logo.bin").write_bytes(b"\x89PNG\0\0")
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "rename")
        head = git.log(repo, all_branches=False)[0]
        files = {f.path: f for f in git.changed_files(repo, head.commit, head.parents[0])}
        assert files["idea2.md"].status == "R" and files["idea2.md"].old_path == "idea.md"
        data = git.show_file(repo, head.commit, "logo.bin")
        assert data is not None and git.decode_text(data) is None

    def test_local_changes(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "notas/plan.md").write_text("cambio\n")
        (repo / "idea.md").unlink()
        (repo / "nuevo.md").write_text("n\n")
        assert [(f.status, f.path) for f in git.local_changes(repo)] == [
            ("D", "idea.md"),
            ("M", "notas/plan.md"),
            ("?", "nuevo.md"),
        ]


# ==================== Screen in a bare App ====================


class _Bare(App):
    pass


async def _open(pilot, screen: GitLogScreen) -> GitLogScreen:
    pilot.app.push_screen(screen)
    await settle(pilot, 2)
    await wait_workers(pilot, "git-log")
    await wait_workers(pilot, "git-log-details")
    return screen


def _subjects(screen: GitLogScreen) -> list[str]:
    return [entry.subject for entry in screen.shown]


@needs_git
class TestScreen:
    async def test_rows_columns_and_header(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = _Bare()
        async with app.run_test(size=(160, 40)) as pilot:
            screen = await _open(pilot, GitLogScreen(repo))
            assert _subjects(screen)[-1] == "one"
            assert screen.header() == "Git log · all branches · 5 commits"
            table = screen.query_one(DataTable)
            merge = next(e for e in screen.shown if e.is_merge)
            row = [str(cell) for cell in table.get_row(merge.commit)]
            subject = row[1]
            assert "[HEAD -> main]" in subject and "[v1]" in subject
            assert "PR #12" in subject and "Merge pull request #12" in subject
            assert row[2:] == ["Ana", merge.date, merge.short]
            squash = next(e for e in screen.shown if e.subject == "idea (#7)")
            assert "PR #7" in str(table.get_row(squash.commit)[1])
            # Graph: the merge row also holds the connector line below it.
            assert "\\" in str(table.get_row(merge.commit)[0])

    async def test_filter_branches_and_merges(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = _Bare()
        async with app.run_test(size=(160, 40)) as pilot:
            screen = await _open(pilot, GitLogScreen(repo))
            await pilot.press("slash")
            assert isinstance(app.focused, Input)
            await pilot.press(*"luis")
            await settle(pilot)
            assert _subjects(screen) == ["two"]
            assert not screen.show_graph
            await pilot.press("enter")
            assert isinstance(app.focused, DataTable)
            screen.query_one(Input).value = ""
            await settle(pilot)
            await pilot.press("m")
            await settle(pilot)
            merges = ["Merge pull request #12 from ana/idea", "idea (#7)"]
            assert sorted(_subjects(screen)) == merges
            await pilot.press("m", "b")
            await wait_workers(pilot, "git-log")
            assert "side work" not in _subjects(screen)
            assert "current branch" in screen.header()

    async def test_details_and_files_then_diff(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = _Bare()
        async with app.run_test(size=(160, 40)) as pilot:
            screen = await _open(pilot, GitLogScreen(repo))
            table = screen.query_one(DataTable)
            two = next(e for e in screen.shown if e.subject == "two")
            table.move_cursor(row=table.get_row_index(two.commit))
            await settle(pilot)
            await wait_workers(pilot, "git-log-details")
            details = screen.details_plain()
            assert two.commit in details and "Luis <luis@example.com>" in details
            assert [f.path for f in screen.files] == ["notas/plan.md"]
            table.focus()
            await pilot.press("enter")
            assert isinstance(app.focused, OptionList)
            await pilot.press("enter")
            await wait_workers(pilot, "git-log-diff")
            diff = app.screen
            assert isinstance(diff, DiffScreen)
            assert diff.model is not None
            assert [(r.left, r.right) for r in diff.model.rows][1] == ("dos", "DOS")
            assert diff.old_label == two.parents[0][:7] and diff.new_label == two.short
            await pilot.press("escape")
            await settle(pilot)
            assert app.screen is screen and screen.selected == two.commit

    async def test_local_changes_row(self, tmp_path: Path):
        repo = _repo(tmp_path)
        (repo / "notas/plan.md").write_text("uno\nDOS\ntres\n")
        app = _Bare()
        async with app.run_test(size=(160, 40)) as pilot:
            screen = await _open(pilot, GitLogScreen(repo))
            table = screen.query_one(DataTable)
            assert table.coordinate_to_cell_key(Coordinate(0, 0)).row_key.value == LOCAL_KEY
            assert "Local changes (1 file)" in str(table.get_row(LOCAL_KEY)[1])
            assert screen.selected == LOCAL_KEY
            assert [(f.status, f.path) for f in screen.files] == [("M", "notas/plan.md")]
            screen.open_diff(LOCAL_KEY, screen.files[0])
            await wait_workers(pilot, "git-log-diff")
            diff = app.screen
            assert isinstance(diff, DiffScreen) and diff.model is not None
            assert diff.model.rows[-1].right == "tres" and diff.model.rows[-1].left is None

    async def test_file_history(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = _Bare()
        async with app.run_test(size=(160, 40)) as pilot:
            screen = await _open(pilot, GitLogScreen(repo, path=repo / "notas/plan.md"))
            assert _subjects(screen) == ["two", "one"]
            assert screen.header() == "Git log · notas/plan.md · 2 commits"


# ==================== App commands ====================


@needs_git
class TestApp:
    async def test_git_log_opens_and_escape_returns(self, tmp_path: Path):
        repo = _repo(tmp_path)
        app = MufoedCliApp(start_path=repo)
        async with app.run_test(size=(160, 40)) as pilot:
            await settle(pilot, 3)
            await app.run_action("git_log")
            await settle(pilot, 2)
            await wait_workers(pilot, "git-log")
            assert isinstance(app.screen, GitLogScreen)
            assert len(app.screen.shown) == 5
            await pilot.press("escape")
            await settle(pilot)
            assert not isinstance(app.screen, GitLogScreen)

    async def test_not_a_repository(self, tmp_path: Path, monkeypatch):
        (tmp_path / "a.md").write_text("x\n")
        app = MufoedCliApp(start_path=tmp_path / "a.md")
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_log")
            await app.run_action("git_log_file")
            assert notes == ["Not in a git repository", "Not in a git repository"]

    async def test_empty_repository(self, tmp_path: Path, monkeypatch):
        _git(tmp_path, "init", "-q")
        app = MufoedCliApp(start_path=tmp_path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_log")
            assert notes == ["No history"]

    async def test_current_file(self, tmp_path: Path, monkeypatch):
        repo = _repo(tmp_path)
        (repo / "nuevo.md").write_text("n\n")
        app = MufoedCliApp(start_path=repo)
        async with app.run_test(size=(160, 40)) as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(repo / "nuevo.md")
            await settle(pilot, 3)
            notes = _notes(app, monkeypatch)
            await app.run_action("git_log_file")
            assert notes == ["No history for nuevo.md"]
            app._open_file_in_tab(repo / "notas/plan.md")
            await settle(pilot, 3)
            await app.run_action("git_log_file")
            await settle(pilot, 2)
            await wait_workers(pilot, "git-log")
            screen = app.screen
            assert isinstance(screen, GitLogScreen)
            assert [e.subject for e in screen.shown] == ["two", "one"]
