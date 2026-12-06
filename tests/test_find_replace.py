"""find-replace: search engine, FindBar, go-to-line and the app flows."""

from __future__ import annotations

from pathlib import Path

import pytest
from textual.app import App, ComposeResult
from textual.coordinate import Coordinate
from textual.widgets import Input, Static, TextArea
from textual.widgets.text_area import Selection

from conftest import settle
from mufoed_cli.app import MufoedCliApp
from mufoed_cli.editing.search import (
    find_matches,
    match_at_or_after,
    match_before,
    parse_goto,
    replace_all,
)
from mufoed_cli.editor import EditorTextArea
from mufoed_cli.editors.csv_editor import CsvEditor
from mufoed_cli.ui.modals import GotoLineModal
from mufoed_cli.ui.widgets import FindBar

TEXT = "uno dos uno tres uno"


# ==================== Engine ====================


class TestEngine:
    def test_find_matches(self):
        assert find_matches([TEXT], "uno", case_sensitive=False) == [
            ((0, 0), (0, 3)),
            ((0, 8), (0, 11)),
            ((0, 17), (0, 20)),
        ]

    def test_case(self):
        assert len(find_matches(["Uno uno"], "uno", case_sensitive=False)) == 2
        assert find_matches(["Uno uno"], "uno", case_sensitive=True) == [((0, 4), (0, 7))]

    def test_empty_query_and_multiple_lines(self):
        assert find_matches(["a"], "", case_sensitive=False) == []
        assert find_matches(["ab", "", "xab"], "ab", case_sensitive=True) == [
            ((0, 0), (0, 2)),
            ((2, 1), (2, 3)),
        ]

    def test_non_overlapping_and_regex_characters_are_literal(self):
        assert len(find_matches(["aaaa"], "aa", case_sensitive=True)) == 2
        assert find_matches(["a.b axb (x)"], ".", case_sensitive=True) == [((0, 1), (0, 2))]
        assert find_matches(["a.b (x)"], "(x)", case_sensitive=True) == [((0, 4), (0, 7))]

    def test_case_insensitive_offsets_are_exact(self):
        # "İ".lower() has two code points; offsets must still match the original line.
        assert find_matches(["İx x"], "x", case_sensitive=False) == [
            ((0, 1), (0, 2)),
            ((0, 3), (0, 4)),
        ]

    def test_wrapping_navigation(self):
        matches = find_matches([TEXT], "uno", case_sensitive=False)
        assert match_at_or_after(matches, (0, 0)) == 0
        assert match_at_or_after(matches, (0, 1)) == 1
        assert match_at_or_after(matches, (0, 18)) == 0
        assert match_before(matches, (0, 8)) == 0
        assert match_before(matches, (0, 0)) == 2
        assert match_at_or_after([], (0, 0)) is None
        assert match_before([], (0, 0)) is None

    def test_replace_all(self):
        assert replace_all(["uno dos uno", "Uno"], "uno", "1", case_sensitive=False) == (
            "1 dos 1\n1",
            3,
        )
        assert replace_all(["a"], "a", r"\1", case_sensitive=True) == (r"\1", 1)
        assert replace_all(["a"], "", "x", case_sensitive=True) == ("a", 0)

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("120", (120, None)),
            (" 120:3 ", (120, 3)),
            ("1 : 2", (1, 2)),
            ("0", None),
            ("3:0", None),
            ("", None),
            ("abc", None),
            ("1:2:3", None),
            ("-4", None),
        ],
    )
    def test_parse_goto(self, raw, expected):
        assert parse_goto(raw) == expected


# ==================== FindBar in a bare app ====================


class _BarApp(App):
    def __init__(self, text: str = TEXT, *, read_only: bool = False):
        super().__init__()
        self.text_area = TextArea(text)
        self.text_area.read_only = read_only
        self.bar = FindBar(id="find-bar")

    def compose(self) -> ComposeResult:
        yield self.text_area
        yield self.bar

    def on_mount(self) -> None:
        self.text_area.focus()


def _count(bar: FindBar) -> str:
    return str(bar.query_one("#find-count", Static).render())


class TestFindBar:
    async def test_type_next_and_wrap(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.bar.open(app.text_area)
            await settle(pilot)
            assert app.bar.is_open
            await pilot.press(*"uno")
            await settle(pilot)
            assert app.text_area.selection == Selection((0, 0), (0, 3))
            assert _count(app.bar) == "1/3"
            await pilot.press("enter")
            await settle(pilot)
            assert app.text_area.selection == Selection((0, 8), (0, 11))
            assert _count(app.bar) == "2/3"
            await pilot.press("f3", "f3")
            await settle(pilot)
            assert app.text_area.selection == Selection((0, 0), (0, 3))
            assert _count(app.bar) == "1/3"

    async def test_previous(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.bar.open(app.text_area)
            await pilot.press(*"uno", "shift+f3")
            await settle(pilot)
            assert _count(app.bar) == "3/3"
            await pilot.press("shift+enter")
            await settle(pilot)
            assert _count(app.bar) == "2/3"

    async def test_no_results_keeps_selection(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.text_area.selection = Selection((0, 4), (0, 7))
            app.bar.open(app.text_area)
            app.bar.query_one("#find-input", Input).value = ""
            await pilot.press(*"cuatro")
            await settle(pilot)
            assert _count(app.bar) == "No results"
            assert app.text_area.selection == Selection((0, 4), (0, 7))

    async def test_prefills_with_the_selection(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.text_area.selection = Selection((0, 8), (0, 11))
            app.bar.open(app.text_area)
            await settle(pilot)
            assert app.bar.query_one("#find-input", Input).value == "uno"
            assert _count(app.bar) == "2/3"

    async def test_toggle_case(self):
        app = _BarApp("Uno uno")
        async with app.run_test() as pilot:
            app.bar.open(app.text_area)
            await pilot.press(*"uno")
            await settle(pilot)
            assert len(app.bar.matches) == 2
            await pilot.press("alt+c")
            await settle(pilot)
            assert len(app.bar.matches) == 1
            assert app.text_area.selection == Selection((0, 4), (0, 7))
            assert str(app.bar.query_one("#find-options", Static).render()) == "Aa"

    async def test_escape_closes_and_focuses_the_text(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.bar.open(app.text_area)
            await pilot.press(*"uno", "enter", "escape")
            await settle(pilot)
            assert not app.bar.is_open
            assert app.focused is app.text_area
            assert app.text_area.selection == Selection((0, 8), (0, 11))

    async def test_replace_one(self):
        app = _BarApp("uno dos uno")
        async with app.run_test() as pilot:
            app.bar.open(app.text_area, replace=True)
            await pilot.press(*"uno", "tab", "1", "enter")
            await settle(pilot)
            assert app.text_area.text == "1 dos uno"
            assert app.text_area.selection == Selection((0, 6), (0, 9))
            assert app.focused is app.bar.query_one("#replace-input", Input)

    async def test_replace_all_is_one_undo_step(self):
        app = _BarApp("uno dos uno\nuno")
        async with app.run_test() as pilot:
            app.bar.open(app.text_area, replace=True)
            await pilot.press(*"uno", "tab", "1", "alt+a")
            await settle(pilot)
            assert app.text_area.text == "1 dos 1\n1"
            await pilot.press("escape")
            await settle(pilot)
            await pilot.press("ctrl+z")
            await settle(pilot)
            assert app.text_area.text == "uno dos uno\nuno"

    async def test_tab_stays_in_the_bar(self):
        app = _BarApp()
        async with app.run_test() as pilot:
            app.bar.open(app.text_area)
            await pilot.press("tab")
            await settle(pilot)
            assert app.focused is app.bar.query_one("#find-input", Input)
            app.bar.close()
            app.bar.open(app.text_area, replace=True)
            await pilot.press("tab")
            await settle(pilot)
            assert app.focused is app.bar.query_one("#replace-input", Input)
            await pilot.press("shift+tab")
            await settle(pilot)
            assert app.focused is app.bar.query_one("#find-input", Input)

    async def test_read_only_never_replaces(self):
        app = _BarApp("uno dos uno", read_only=True)
        async with app.run_test() as pilot:
            app.bar.open(app.text_area, replace=True)
            await pilot.press(*"uno", "tab", "1", "enter", "alt+a")
            await settle(pilot)
            assert app.text_area.text == "uno dos uno"


# ==================== Go to line modal ====================


class _ModalHost(App):
    def __init__(self, modal: GotoLineModal):
        super().__init__()
        self.modal = modal
        self.results: list = []

    def on_mount(self) -> None:
        self.push_screen(self.modal, self.results.append)


class TestGotoModal:
    async def test_valid_and_invalid(self):
        app = _ModalHost(GotoLineModal(200))
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press(*"500", "enter")
            await settle(pilot)
            assert app.screen is app.modal
            assert "200" in str(app.modal.query_one("#goto-error", Static).render())
            app.modal.query_one("#goto-input", Input).value = ""
            await pilot.press(*"12:3", "enter")
            await settle(pilot)
            assert app.results == [(12, 3)]

    async def test_garbage_and_escape(self):
        app = _ModalHost(GotoLineModal(10))
        async with app.run_test() as pilot:
            await settle(pilot)
            await pilot.press(*"x", "enter")
            await settle(pilot)
            assert app.screen is app.modal
            await pilot.press("escape")
            await settle(pilot)
            assert app.results == [None]


# ==================== App flows ====================


def _bar(app: MufoedCliApp) -> FindBar:
    return app.query_one("#find-bar", FindBar)


class TestAppFlows:
    async def test_ctrl_f_searches_instead_of_deleting(self, tmp_path: Path):
        path = tmp_path / "a.md"
        path.write_text(TEXT + "\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            await pilot.press("ctrl+f")
            await settle(pilot)
            assert editor.text == TEXT + "\n"
            assert _bar(app).is_open and _bar(app).target is editor
            await pilot.press(*"tres")
            await settle(pilot)
            assert editor.selection == Selection((0, 12), (0, 16))
            await pilot.press("escape")
            await settle(pilot)
            assert app.focused is editor

    async def test_palette_commands_exist(self):
        from mufoed_cli.ui.commands import EditorCommandProvider

        assert [name for name, _a, _h in EditorCommandProvider.COMMANDS] == [
            "find",
            "replace",
            "go to line",
            "open file",
            "open recent",
            "new file in explorer",
            "new folder",
            "rename or move",
            "toggle view",
            "toggle focus",
            "insert row",
            "toggle word wrap",
            "toggle split preview",
            "edit theme",
            "select theme",
            "git diff",
            "git log",
            "git log (current file)",
            "git changes",
            "git commit",
            "git push",
            "git pull",
            "git discard changes",
            "git file history",
        ]
        assert EditorCommandProvider in MufoedCliApp.COMMANDS

    async def test_replace_in_read_only_warns(self, tmp_path: Path, monkeypatch):
        path = tmp_path / "a.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        notes: list[str] = []
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            editor.read_only = True
            monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
            await pilot.press("ctrl+r")
            await settle(pilot)
            assert notes == ["This file is read-only"]
            assert not _bar(app).is_open
            assert editor.text == "uno\n"

    async def test_csv_text_view_and_table(self, tmp_path: Path, monkeypatch):
        path = tmp_path / "b.csv"
        path.write_text("h1,h2\naa,bb\n")
        app = MufoedCliApp(start_path=path)
        notes: list[str] = []
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
            await pilot.press("ctrl+f")
            await settle(pilot)
            assert not _bar(app).is_open
            assert notes and "text view" in notes[0]
            await pilot.press("ctrl+comma")
            await settle(pilot, 3)
            content = app.tab_manager.get_current_content()
            assert isinstance(content, CsvEditor)
            await pilot.press("ctrl+f", *"bb")
            await settle(pilot)
            raw = content.raw_editor
            assert raw is not None and _bar(app).target is raw
            assert raw.selection == Selection((1, 3), (1, 5))
            # Toggling the view closes the bar.
            await pilot.press("escape", "ctrl+f")
            await settle(pilot)
            raw.focus()
            await pilot.press("ctrl+comma")
            await settle(pilot, 3)
            assert not _bar(app).is_open

    async def test_switching_tabs_closes_the_bar(self, tmp_path: Path):
        a = tmp_path / "a.md"
        a.write_text("uno\n")
        b = tmp_path / "b.md"
        b.write_text("dos\n")
        app = MufoedCliApp(start_path=a)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            app._open_file_in_tab(b)
            await settle(pilot, 3)
            await pilot.press("ctrl+f")
            await settle(pilot)
            assert _bar(app).is_open
            await pilot.press("ctrl+pageup")
            await settle(pilot, 3)
            assert not _bar(app).is_open

    async def test_go_to_line_in_text(self, tmp_path: Path):
        path = tmp_path / "a.txt"
        path.write_text("\n".join(f"line {i}" for i in range(200)) + "\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            editor = app.tab_manager.get_current_content()
            assert isinstance(editor, EditorTextArea)
            await pilot.press("ctrl+g")
            await settle(pilot)
            assert isinstance(app.screen, GotoLineModal)
            await pilot.press(*"120:3", "enter")
            await settle(pilot)
            assert editor.cursor_location == (119, 2)
            assert app.focused is editor
            await pilot.press("ctrl+g", *"5:99", "enter")
            await settle(pilot)
            assert editor.cursor_location == (4, len("line 4"))

    async def test_go_to_row_in_the_table(self, tmp_path: Path):
        path = tmp_path / "b.csv"
        path.write_text("h1,h2\n" + "\n".join(f"{i},{i}" for i in range(50)) + "\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            content = app.tab_manager.get_current_content()
            assert isinstance(content, CsvEditor)
            await pilot.press("right", "ctrl+g")
            await settle(pilot)
            assert isinstance(app.screen, GotoLineModal)
            await pilot.press(*"30", "enter")
            await settle(pilot)
            grid = content.grid
            assert grid is not None
            assert grid.cursor_coordinate == Coordinate(29, 1)

    async def test_shortcuts_are_off_in_dialogs(self, tmp_path: Path):
        path = tmp_path / "a.md"
        path.write_text("uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test() as pilot:
            await settle(pilot, 3)
            await pilot.press("ctrl+g")
            await settle(pilot)
            await pilot.press("ctrl+f")
            await settle(pilot)
            assert isinstance(app.screen, GotoLineModal)
            assert not _bar(app).is_open


# ==================== Layout (B22) ====================


class TestBottomLayout:
    async def test_status_bar_and_find_bar_are_visible(self, tmp_path: Path):
        from textual.widgets import Footer

        path = tmp_path / "a.md"
        path.write_text("uno dos uno\n")
        app = MufoedCliApp(start_path=path)
        async with app.run_test(size=(100, 30)) as pilot:
            await settle(pilot, 3)
            status = app.query_one("#status-bar", Static)
            footer = app.query_one(Footer)
            assert footer.region.y == 29
            assert status.region.y == 28 and status.region.height == 1
            await pilot.press("ctrl+f", *"uno")
            await settle(pilot, 3)
            bar = _bar(app)
            assert bar.region.bottom == status.region.y
            assert status.region.y == 28
            assert not bar.region.overlaps(status.region)
            assert not status.region.overlaps(footer.region)
            assert not app.query_one("#main-tabs").region.overlaps(bar.region)
