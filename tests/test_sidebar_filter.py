"""sidebar-filter: type to filter the explorer, Esc to restore it."""

from __future__ import annotations

from pathlib import Path

from rich.style import Style
from textual.app import App, ComposeResult

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers.file_manager import FileManager
from vg_notebook.theme.defaults import DEFAULT_PALETTE
from vg_notebook.ui.widgets import AsciiDirectoryTree


def _touch(root: Path, *relative: str) -> None:
    for rel in relative:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")


def _visible(tree: AsciiDirectoryTree) -> list[str]:
    """Visible entries as indented relative names, in display order."""
    root = Path(tree.root.data.path)
    lines: list[str] = []

    def walk(node, depth):
        for child in node.children:
            lines.append("  " * depth + Path(child.data.path).name)
            if child.is_expanded:
                walk(child, depth + 1)

    walk(tree.root, 0)
    assert root
    return lines


class _TreeApp(App):
    def __init__(self, root: Path):
        super().__init__()
        self.explorer = AsciiDirectoryTree(root)

    def compose(self) -> ComposeResult:
        yield self.explorer

    def on_mount(self) -> None:
        self.explorer.focus()


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


class TestListingWithDirs:
    def test_include_dirs(self, tmp_path: Path):
        _touch(tmp_path, "notas/2026/plan.md", ".git/config", "a.txt")
        names = [
            p.relative_to(tmp_path).as_posix()
            for p in FileManager.list_project_files(tmp_path, include_dirs=True)
        ]
        assert names == ["a.txt", "notas", "notas/2026", "notas/2026/plan.md"]


class TestFilter:
    async def test_type_shows_matches_with_ancestors_and_highlight(self, tmp_path: Path):
        _touch(tmp_path, "notas/2026/plan.md", "otros/lista.txt", "zz.txt")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press(*"PLAN")
            await _wait(pilot)
            tree = app.explorer
            assert tree.is_filtering and tree.filter_text == "PLAN"
            assert tree.border_title == "filter: PLAN (1)"
            assert tree.has_class("-filtering")
            assert _visible(tree) == ["notas", "  2026", "    plan.md"]
            node = tree.cursor_node
            assert node is not None and Path(node.data.path).name == "plan.md"
            label = node.label
            assert label.plain == "plan.md"
            # Bold, in the palette's yellow (Dracula's by default)
            assert any(
                isinstance(span.style, Style)
                and span.style.bold
                and span.style.color == Style(color=DEFAULT_PALETTE["yellow"]).color
                and (span.start, span.end) == (0, 4)
                for span in label.spans
            )

    async def test_folders_match_and_siblings_are_sorted(self, tmp_path: Path):
        _touch(tmp_path, "b/plan2.md", "plan/x.txt", "a_plan.md")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press(*"plan")
            await _wait(pilot)
            # Folders first, then files, by name; "plan" folder matches itself.
            assert _visible(app.explorer) == ["b", "  plan2.md", "plan", "a_plan.md"]
            assert app.explorer.match_count == 3

    async def test_backspace_until_empty_restores(self, tmp_path: Path):
        _touch(tmp_path, "notas/plan.md", "otros/lista.txt")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            before = _visible(app.explorer)
            await pilot.press("p", "backspace")
            await _wait(pilot)
            assert not app.explorer.is_filtering
            assert app.explorer.border_title is None
            assert _visible(app.explorer) == before

    async def test_escape_restores_expanded_folders(self, tmp_path: Path):
        _touch(tmp_path, "notas/2026/plan.md", "otros/lista.txt")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            tree = app.explorer
            otros = next(c for c in tree.root.children if Path(c.data.path).name == "otros")
            otros.expand()
            await _wait(pilot)
            before = _visible(tree)
            assert before == ["notas", "otros", "  lista.txt"]
            await pilot.press(*"plan", "escape")
            await _wait(pilot, 10)
            assert not tree.is_filtering
            assert not tree.has_class("-filtering")
            assert _visible(tree) == before
            # The highlighted plan.md is hidden: the cursor goes to its visible parent.
            node = tree.cursor_node
            assert node is not None and Path(node.data.path).name == "notas"

    async def test_space_without_filter_toggles(self, tmp_path: Path):
        _touch(tmp_path, "notas/plan.md")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press("space")
            await _wait(pilot)
            assert not app.explorer.is_filtering

    async def test_space_inside_a_filter(self, tmp_path: Path):
        _touch(tmp_path, "mi plan.md", "plan.md")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press("i", "space", "p")
            await _wait(pilot)
            assert app.explorer.filter_text == "i p"
            assert _visible(app.explorer) == ["mi plan.md"]

    async def test_no_matches(self, tmp_path: Path):
        _touch(tmp_path, "a.txt")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press(*"zzz")
            await _wait(pilot)
            assert app.explorer.border_title == "filter: zzz (0)"
            assert _visible(app.explorer) == []

    async def test_reload_keeps_the_filter(self, tmp_path: Path):
        _touch(tmp_path, "plan.md")
        app = _TreeApp(tmp_path)
        async with app.run_test() as pilot:
            await _wait(pilot)
            await pilot.press(*"plan")
            await _wait(pilot)
            _touch(tmp_path, "plan2.md")
            await app.explorer.reload()
            await _wait(pilot)
            assert app.explorer.is_filtering
            assert _visible(app.explorer) == ["plan.md", "plan2.md"]


class TestFilterInTheApp:
    async def test_enter_opens_and_keeps_the_filter(self, tmp_path: Path):
        _touch(tmp_path, "notas/2026/plan.md", "otros/lista.txt")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            tree = app.query_one("#sidebar", AsciiDirectoryTree)
            tree.focus()
            await _wait(pilot)
            await pilot.press(*"plan")
            await _wait(pilot)
            await pilot.press("enter")
            await _wait(pilot, 10)
            content = app.tab_manager.get_current_content()
            assert isinstance(content, EditorTextArea)
            assert content.file_path is not None and content.file_path.name == "plan.md"
            assert tree.is_filtering

    async def test_app_shortcuts_still_work_while_filtering(self, tmp_path: Path):
        _touch(tmp_path, "plan.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            tree = app.query_one("#sidebar", AsciiDirectoryTree)
            tree.focus()
            await pilot.press(*"pl", "ctrl+n")
            await _wait(pilot)
            assert app.tab_manager.get_current_content() is not None


class TestFilterSurvivesRefresh:
    async def test_delete_with_the_filter_active(self, tmp_path: Path, monkeypatch):
        trashed: list[Path] = []

        def trash(path: Path) -> None:
            trashed.append(path)
            path.unlink()

        monkeypatch.setattr(FileManager, "trash", staticmethod(trash))
        _touch(tmp_path, "plan.md", "plan2.md", "otro.txt")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            tree = app.query_one("#sidebar", AsciiDirectoryTree)
            tree.focus()
            await pilot.press(*"plan")
            await _wait(pilot)
            await pilot.press("delete")
            await settle(pilot, 3)
            await pilot.click("#confirm-delete")
            await _wait(pilot, 10)
            assert trashed == [tmp_path / "plan.md"]
            assert tree.is_filtering
            assert _visible(tree) == ["plan2.md"]

    async def test_saving_a_new_file_keeps_the_filter(self, tmp_path: Path):
        from conftest import answer_filename

        _touch(tmp_path, "plan.md")
        app = VgNotebookApp()
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            tree = app.query_one("#sidebar", AsciiDirectoryTree)
            tree.focus()
            await pilot.press(*"plan")
            await _wait(pilot)
            await pilot.press("ctrl+n", "x", "ctrl+s")
            await settle(pilot, 3)
            await answer_filename(pilot, "plan-nuevo.md")
            await _wait(pilot, 10)
            assert (tmp_path / "plan-nuevo.md").exists()
            assert tree.is_filtering
            assert _visible(tree) == ["plan-nuevo.md", "plan.md"]
