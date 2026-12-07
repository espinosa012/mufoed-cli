"""side-by-side-diff: aligned model, colours, the view and the full-screen viewer."""

from __future__ import annotations

import json

from textual.app import App, ComposeResult

from conftest import settle
from mufoed_cli.editing.side_by_side import RowKind, build_rows, inline_spans, split_lines
from mufoed_cli.managers import paths
from mufoed_cli.theme.builder import load_diff_styles, mix
from mufoed_cli.ui.screens import DiffScreen
from mufoed_cli.ui.widgets.side_by_side_view import SideBySideView

# ==================== Model ====================


class TestModel:
    def test_split_lines(self):
        assert split_lines("") == []
        assert split_lines("a\nb\n") == ["a", "b"]
        assert split_lines("a\r\nb") == ["a", "b"]
        assert split_lines("a\n\n") == ["a", ""]

    def test_identical(self):
        model = build_rows("uno\ndos\n", "uno\ndos\n")
        assert model.identical
        assert [row.kind for row in model.rows] == [RowKind.EQUAL, RowKind.EQUAL]

    def test_inserted_line_leaves_a_gap(self):
        model = build_rows("uno\ndos\n", "uno\ndos\ntres\n")
        last = model.rows[-1]
        assert last.kind is RowKind.INSERTED
        assert (last.left_number, last.left) == (None, None)
        assert (last.right_number, last.right) == (3, "tres")
        assert model.rows[1].left == model.rows[1].right == "dos"
        assert model.changes == (2,)

    def test_deleted_line(self):
        model = build_rows("uno\ndos\ntres\n", "uno\ntres\n")
        deleted = model.rows[1]
        assert deleted.kind is RowKind.DELETED
        assert (deleted.left_number, deleted.right) == (2, None)
        assert model.rows[2].left_number == 3 and model.rows[2].right_number == 2

    def test_modified_line_with_spans(self):
        model = build_rows("uno\nla casa\n", "uno\nla cosa\n")
        row = model.rows[1]
        assert row.kind is RowKind.MODIFIED
        assert row.left == "la casa" and row.right == "la cosa"
        assert row.left_spans == ((4, 5),) and row.right_spans == ((4, 5),)

    def test_replace_with_more_new_lines(self):
        model = build_rows("a\nb\nz\n", "a\nB\nC\nz\n")
        kinds = [row.kind for row in model.rows]
        assert kinds == [RowKind.EQUAL, RowKind.MODIFIED, RowKind.INSERTED, RowKind.EQUAL]
        assert model.changes == (1,)

    def test_separate_blocks(self):
        old = "".join(f"{n}\n" for n in range(300))
        new = old.replace("3\n", "tres\n", 1).replace("200\n", "doscientos\n", 1)
        model = build_rows(old, new)
        assert len(model.changes) == 2
        assert model.rows[model.changes[1]].left == "200"

    def test_added_and_deleted_files(self):
        added = build_rows("", "a\nb\n")
        assert all(row.kind is RowKind.INSERTED for row in added.rows)
        deleted = build_rows("a\nb\n", "")
        assert all(row.kind is RowKind.DELETED for row in deleted.rows)

    def test_long_lines_are_marked_whole(self):
        left, right = inline_spans("a" * 3000, "b" * 3000)
        assert left == ((0, 3000),) and right == ((0, 3000),)


# ==================== Colours ====================


class TestStyles:
    def test_from_palette(self):
        styles = load_diff_styles()
        assert styles.deleted.bgcolor is not None and styles.inserted.bgcolor is not None
        assert styles.deleted.bgcolor != styles.inserted.bgcolor != styles.modified.bgcolor
        assert styles.deleted_span.bgcolor != styles.deleted.bgcolor

    def test_user_palette(self):
        paths.ensure_parent(paths.user_theme_file())
        paths.user_theme_file().write_text(json.dumps({"palette": {"green": "#00ff00"}}))
        styles = load_diff_styles()
        assert styles.inserted.bgcolor is not None
        assert styles.inserted.bgcolor.name == mix("#00ff00", "#282a36", 0.25)


# ==================== View ====================


class _ViewApp(App):
    def __init__(self, old: str, new: str) -> None:
        super().__init__()
        self.model = build_rows(old, new)
        self.changes: list[tuple[int, int]] = []

    def compose(self) -> ComposeResult:
        yield SideBySideView(self.model)

    def on_side_by_side_view_change_changed(self, message: SideBySideView.ChangeChanged):
        self.changes.append((message.index, message.total))


class TestView:
    async def test_columns_are_aligned(self):
        app = _ViewApp("uno\ndos\n", "uno\ndos\ntres\n")
        async with app.run_test(size=(60, 10)) as pilot:
            await settle(pilot, 3)
            view = app.query_one(SideBySideView)
            lines = view.rendered_lines()
            assert lines[0].startswith("1  uno") and "│1  uno" in lines[0]
            left, _, right = lines[2].partition("│")
            assert left.strip() == ""
            assert right.startswith("3  tres")

    async def test_next_change_scrolls_both_columns(self):
        old = "".join(f"{n}\n" for n in range(300))
        new = old.replace("3\n", "tres\n", 1).replace("200\n", "doscientos\n", 1)
        app = _ViewApp(old, new)
        async with app.run_test(size=(60, 12)) as pilot:
            await settle(pilot, 3)
            view = app.query_one(SideBySideView)
            view.focus()
            assert app.changes[-1] == (0, 2)
            await pilot.press("n")
            await settle(pilot)
            assert app.changes[-1] == (1, 2)
            assert any("200" in line and "doscientos" in line for line in view.rendered_lines())
            await pilot.press("shift+f7")
            await settle(pilot)
            assert app.changes[-1] == (0, 2)
            await pilot.press("pagedown")
            await settle(pilot)
            first = view.rendered_lines()[0]
            left, _, right = first.partition("│")
            assert left.split()[0] == right.split()[0]

    async def test_horizontal_scroll(self):
        app = _ViewApp("x" * 10 + "FIN\n", "y" * 10 + "FIN\n")
        async with app.run_test(size=(30, 6)) as pilot:
            await settle(pilot, 3)
            view = app.query_one(SideBySideView)
            view.focus()
            assert "FIN" not in view.rendered_lines()[0]
            for _ in range(10):
                await pilot.press("right")
            await settle(pilot)
            assert view.rendered_lines()[0].count("FIN") == 2


# ==================== Screen ====================


class _Bare(App):
    pass


class TestDiffScreen:
    async def test_header_counts_changes_and_escape_closes(self):
        app = _Bare()
        async with app.run_test(size=(80, 20)) as pilot:
            screen = DiffScreen("plan.md", "uno\ndos\n", "uno\nDOS\n", old_label="HEAD")
            app.push_screen(screen)
            await settle(pilot, 4)
            assert screen.header_text == "plan.md · change 1/1"
            await pilot.press("escape")
            await settle(pilot)
            assert app.screen is not screen

    async def test_no_differences(self):
        app = _Bare()
        async with app.run_test() as pilot:
            screen = DiffScreen("a.md", "x\n", "x\n")
            app.push_screen(screen)
            await settle(pilot, 3)
            assert screen.header_text == "a.md · No differences"

    async def test_binary(self):
        app = _Bare()
        async with app.run_test() as pilot:
            screen = DiffScreen("logo.png", None, "x")
            app.push_screen(screen)
            await settle(pilot, 3)
            assert screen.message == "Binary file"
            assert not screen.query(SideBySideView)
