"""Configurable colour palette (openspec change theme-palette)."""

from __future__ import annotations

import json
from dataclasses import fields
from pathlib import Path

import pytest
from rich.color import ColorParseError
from rich.style import Style
from rich.text import Text
from textual.app import App, ComposeResult
from textual.theme import BUILTIN_THEMES, Theme

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.theme import (
    build_app_theme,
    build_text_area_theme,
    load_csv_theme,
    load_explorer_styles,
)
from vg_notebook.theme.defaults import DEFAULT_PALETTE, DEFAULT_THEME, THEME_SCOPES
from vg_notebook.theme.loader import ThemeLoader
from vg_notebook.theme.parser import StyleParser, is_color, resolve_color
from vg_notebook.ui.widgets import AsciiDirectoryTree

FIXTURES = Path(__file__).parent / "fixtures"
PACKAGED_THEME = ThemeLoader._default_theme_path()
DEFAULT_COLOURS = (
    "background",
    "surface",
    "panel",
    "current_line",
    "selection",
    "foreground",
    "comment",
    "cyan",
    "green",
    "orange",
    "pink",
    "purple",
    "red",
    "yellow",
)


def _hex(style: Style | None) -> str | None:
    assert style is not None
    return style.color.name if style.color is not None else None


def _bg(style: Style | None) -> str | None:
    assert style is not None
    return style.bgcolor.name if style.bgcolor is not None else None


def _write(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _user_loader(tmp_path: Path, data: object | None = None) -> ThemeLoader:
    """A loader with the packaged theme and, if given, a user theme with ``data``."""
    user = tmp_path / "user-theme.json"
    if data is not None:
        _write(user, data)
    return ThemeLoader(user_theme_path=user)


class _Harness(App):
    def __init__(self, editor: EditorTextArea) -> None:
        super().__init__()
        self.editor = editor

    def compose(self) -> ComposeResult:
        yield self.editor


# --- Defaults keep their colours ----------------------------------------------


def test_default_palette_has_the_dracula_colours():
    assert tuple(DEFAULT_PALETTE) == DEFAULT_COLOURS
    assert DEFAULT_PALETTE["pink"] == "#ff79c6"
    assert DEFAULT_PALETTE["background"] == "#282a36"


def test_default_theme_references_resolve_to_the_previous_colours():
    before = json.loads((FIXTURES / "default_theme_before_palette.json").read_text())
    assert set(before["theme"]) == set(DEFAULT_THEME)
    for scope in THEME_SCOPES:
        assert set(before["theme"][scope]) == set(DEFAULT_THEME[scope]), scope
        for token, old in before["theme"][scope].items():
            new = DEFAULT_THEME[scope][token]
            if isinstance(old, list):
                assert isinstance(new, list)
                assert [resolve_color(c, DEFAULT_PALETTE) for c in new] == old
            else:
                assert StyleParser.parse(new, DEFAULT_PALETTE) == StyleParser.parse(old), token
    for name, color in before["base_colors"].items():
        assert DEFAULT_PALETTE[name] == color


def test_packaged_theme_resolves_to_the_previous_styles(tmp_path):
    missing = tmp_path / "missing.json"
    before = ThemeLoader(FIXTURES / "packaged_theme_before_palette.json", user_theme_path=missing)
    after = ThemeLoader(user_theme_path=missing)
    assert after.load_scoped() == before.load_scoped()


def test_packaged_theme_only_has_hex_colours_in_its_palette():
    packaged = json.loads(PACKAGED_THEME.read_text(encoding="utf-8"))
    assert packaged["palette"] == DEFAULT_PALETTE
    for scope in THEME_SCOPES:
        for token, value in packaged[scope].items():
            assert "#" not in json.dumps(value), (scope, token, value)


# --- Parser -------------------------------------------------------------------


def test_reference_with_background():
    style = StyleParser.parse("bold $background on $yellow", DEFAULT_PALETTE)
    assert style.bold
    assert _hex(style) == "#282a36"
    assert _bg(style) == "#f1fa8c"


def test_reference_in_italic_style():
    style = StyleParser.parse("italic $cyan", DEFAULT_PALETTE)
    assert style.italic and _hex(style) == "#8be9fd"


def test_unknown_reference_is_invalid():
    with pytest.raises(ColorParseError):
        StyleParser.parse("bold $nocolor", DEFAULT_PALETTE)
    assert StyleParser.try_parse("bold $nocolor", DEFAULT_PALETTE) is None
    assert StyleParser.try_parse("on $nocolor", DEFAULT_PALETTE) is None


def test_reference_without_palette_stays_invalid():
    assert StyleParser.try_parse("bold $pink") is None
    assert not is_color("$pink")


def test_colour_references():
    assert resolve_color("$red", DEFAULT_PALETTE) == "#ff5555"
    assert resolve_color("#00ff00", DEFAULT_PALETTE) == "#00ff00"
    assert resolve_color("$nocolor", DEFAULT_PALETTE) is None
    assert resolve_color(3, DEFAULT_PALETTE) is None


# --- Palette layers -----------------------------------------------------------


def test_default_values_without_a_user_palette(tmp_path):
    palette = _user_loader(tmp_path).palette()
    assert palette == DEFAULT_PALETTE


def test_changing_a_colour(tmp_path):
    loader = _user_loader(tmp_path, {"palette": {"pink": "#ff0000"}})
    assert _hex(loader.styles_for("markdown")["heading1"]) == "#ff0000"
    assert _hex(loader.styles_for("python")["keyword"]) == "#ff0000"
    palette = loader.palette()
    assert palette["pink"] == "#ff0000"
    assert {k: v for k, v in palette.items() if k != "pink"} == {
        k: v for k, v in DEFAULT_PALETTE.items() if k != "pink"
    }


def test_new_colour(tmp_path):
    loader = _user_loader(
        tmp_path, {"palette": {"teal": "#008080"}, "markdown": {"heading2": "bold $teal"}}
    )
    heading2 = loader.styles_for("markdown")["heading2"]
    assert heading2.bold and _hex(heading2) == "#008080"


def test_user_palette_changes_the_packaged_tokens(tmp_path):
    loader = _user_loader(tmp_path, {"palette": {"comment": "#888888"}})
    assert _hex(loader.styles_for("python")["comment"]) == "#888888"
    assert _hex(loader.styles_for("markdown")["heading1.marker"]) == "#888888"


def test_column_colours_with_references(tmp_path):
    _write(tmp_path / "theme.json", {"csv": {"column_colors": ["$red", "$green"]}})
    assert load_csv_theme()["column_colors"] == ["#ff5555", "#50fa7b"]


def test_csv_styles_follow_the_palette(tmp_path):
    _write(tmp_path / "theme.json", {"palette": {"current_line": "#123456"}})
    cursor_row = load_csv_theme()["cursor_row"]
    assert isinstance(cursor_row, Style)
    assert _bg(cursor_row) == "#123456"


def test_malformed_hex_keeps_previous_colour(tmp_path):
    palette = _user_loader(tmp_path, {"palette": {"pink": "#ff00", "green": "#00ff00"}}).palette()
    assert palette["pink"] == "#ff79c6"
    assert palette["green"] == "#00ff00"


@pytest.mark.parametrize("value", ["red", "#ff79c6ff", "$green", 12, None, ["#ff0000"]])
def test_palette_only_accepts_rrggbb(tmp_path, value):
    palette = _user_loader(tmp_path, {"palette": {"pink": value}}).palette()
    assert palette["pink"] == "#ff79c6"


def test_palette_colours_are_case_insensitive(tmp_path):
    palette = _user_loader(tmp_path, {"palette": {"pink": "#FF00AA"}}).palette()
    assert palette["pink"] == "#ff00aa"


def test_palette_that_is_not_an_object_is_ignored(tmp_path):
    loader = _user_loader(tmp_path, {"palette": "rojo", "markdown": {"heading2": "bold #00ff00"}})
    assert loader.palette() == DEFAULT_PALETTE
    assert _hex(loader.styles_for("markdown")["heading2"]) == "#00ff00"


def test_unknown_reference_keeps_previous_style(tmp_path):
    packaged = _user_loader(tmp_path).styles_for("markdown")["heading1"]
    loader = _user_loader(tmp_path, {"markdown": {"heading1": "bold $nocolor"}})
    assert loader.styles_for("markdown")["heading1"] == packaged


def test_palette_in_a_flat_theme(tmp_path):
    loader = _user_loader(tmp_path, {"palette": {"pink": "#ff0000"}, "heading_2": "bold $pink"})
    styles = loader.styles_for("markdown")
    assert _hex(styles["heading2"]) == "#ff0000"
    assert "palette" not in loader.load()


async def test_markdown_opens_with_unknown_reference(tmp_path):
    _write(tmp_path / "theme.json", {"markdown": {"heading1": "bold $nocolor"}})
    editor = EditorTextArea("# hola\n", file_path=tmp_path / "a.md")
    async with _Harness(editor).run_test() as pilot:
        await settle(pilot)
        packaged = ThemeLoader(user_theme_path=tmp_path / "missing.json").styles_for("markdown")
        assert editor._theme.syntax_styles["heading1"] == packaged["heading1"]


# --- Editor base colours ------------------------------------------------------


def test_text_area_theme_uses_the_palette(tmp_path):
    _write(
        tmp_path / "theme.json",
        {"palette": {"background": "#101010", "selection": "#202020", "comment": "#303030"}},
    )
    theme = build_text_area_theme(scope="markdown")
    assert _bg(theme.base_style) == "#101010"
    assert _hex(theme.base_style) == DEFAULT_PALETTE["foreground"]
    assert _hex(theme.gutter_style) == "#303030"
    assert _hex(theme.cursor_style) == "#101010"
    assert _bg(theme.selection_style) == "#202020"
    assert _bg(theme.bracket_matching_style) == "#202020"
    assert _bg(theme.cursor_line_style) == DEFAULT_PALETTE["current_line"]


async def test_editor_background(tmp_path):
    _write(tmp_path / "theme.json", {"palette": {"background": "#101010"}})
    editor = EditorTextArea("hola\n", file_path=tmp_path / "a.txt")
    async with _Harness(editor).run_test() as pilot:
        await settle(pilot)
        assert _bg(editor._theme.base_style) == "#101010"
        assert editor.styles.background.hex.lower() == "#101010"


# --- Interface theme ----------------------------------------------------------


def test_default_app_theme_matches_dracula(tmp_path):
    theme = build_app_theme(_user_loader(tmp_path))
    dracula = BUILTIN_THEMES["dracula"]
    assert theme.name == "vg-notebook"
    for field in fields(Theme):
        if field.name == "name":
            continue
        ours, theirs = getattr(theme, field.name), getattr(dracula, field.name)
        if isinstance(theirs, str):
            assert isinstance(ours, str)
            ours, theirs = ours.lower(), theirs.lower()
        elif isinstance(theirs, dict):
            ours = {k: v.lower() for k, v in ours.items()}
            theirs = {k: v.lower() for k, v in theirs.items()}
        assert ours == theirs, field.name


def test_own_accent(tmp_path):
    theme = build_app_theme(_user_loader(tmp_path, {"ui": {"accent": "$cyan"}}))
    assert theme.accent == DEFAULT_PALETTE["cyan"]
    assert theme.primary == DEFAULT_PALETTE["purple"]
    assert theme.background == DEFAULT_PALETTE["background"]


def test_ui_role_with_hex(tmp_path):
    theme = build_app_theme(_user_loader(tmp_path, {"ui": {"primary": "#ABCDEF"}}))
    assert theme.primary == "#abcdef"


@pytest.mark.parametrize("value", ["$nocolor", "red", "#abc", 7, None])
def test_invalid_ui_role_keeps_default(tmp_path, value):
    theme = build_app_theme(_user_loader(tmp_path, {"ui": {"primary": value}}))
    assert theme.primary == DEFAULT_PALETTE["purple"]


def test_unknown_ui_role_is_ignored(tmp_path):
    loader = _user_loader(tmp_path, {"ui": {"sparkle": "#ffffff"}})
    assert "sparkle" not in loader.ui_colors()
    assert build_app_theme(loader).primary == DEFAULT_PALETTE["purple"]


def test_ui_follows_the_palette(tmp_path):
    theme = build_app_theme(_user_loader(tmp_path, {"palette": {"purple": "#123456"}}))
    assert theme.primary == "#123456"


async def test_app_starts_with_the_palette_theme():
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        assert app.theme == "vg-notebook"
        assert app.current_theme.primary == "#bd93f9"
        assert app.current_theme.background == "#282a36"


async def test_app_background_follows_the_palette(tmp_path):
    _write(tmp_path / "theme.json", {"palette": {"background": "#101010"}})
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        assert app.current_theme.background == "#101010"
        assert app.screen.styles.background.hex.lower() == "#101010"


async def test_app_starts_with_an_invalid_ui_role(tmp_path):
    _write(tmp_path / "theme.json", {"ui": {"primary": "$nocolor"}})
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        assert app.current_theme.primary == DEFAULT_PALETTE["purple"]


# --- Explorer -----------------------------------------------------------------


class _TreeApp(App):
    def __init__(self, root: Path) -> None:
        super().__init__()
        self.root_path = root

    def compose(self) -> ComposeResult:
        yield AsciiDirectoryTree(self.root_path)


def _mark_style(tree: AsciiDirectoryTree, name: str) -> Style:
    node = next(c for c in tree.root.children if c.data is not None and c.data.path.name == name)
    label = tree.render_label(node, tree.rich_style, tree.rich_style)
    mark_start = len(label.plain) - 1
    spans = [span for span in label.spans if span.start == mark_start]
    assert spans, label.spans
    style = spans[-1].style
    assert isinstance(style, Style)
    return style


async def test_modified_mark_uses_the_palette(tmp_path):
    _write(tmp_path / "theme.json", {"palette": {"yellow": "#ffff00"}})
    (tmp_path / "a.txt").write_text("x\n")
    (tmp_path / "b.txt").write_text("x\n")
    (tmp_path / "c.txt").write_text("x\n")
    app = _TreeApp(tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        tree = app.query_one(AsciiDirectoryTree)
        tree.set_git_status(
            {tmp_path / "a.txt": "M", tmp_path / "b.txt": "U", tmp_path / "c.txt": "R"}
        )
        await settle(pilot)
        assert _hex(_mark_style(tree, "a.txt")) == "#ffff00"
        unmerged = _mark_style(tree, "b.txt")
        assert unmerged.bold and _hex(unmerged) == DEFAULT_PALETTE["red"]
        assert _hex(_mark_style(tree, "c.txt")) == DEFAULT_PALETTE["cyan"]


def test_explorer_styles_follow_the_palette(tmp_path):
    styles = load_explorer_styles(_user_loader(tmp_path, {"palette": {"green": "#00aa00"}}))
    assert _hex(styles.git["A"]) == "#00aa00"
    assert styles.git["?"].dim and _hex(styles.git["?"]) == "#00aa00"
    assert styles.match.bold and _hex(styles.match) == DEFAULT_PALETTE["yellow"]


async def test_filter_highlight_uses_the_palette(tmp_path):
    _write(tmp_path / "theme.json", {"palette": {"yellow": "#ffff00"}})
    (tmp_path / "plan.md").write_text("x\n")
    app = _TreeApp(tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app.query_one(AsciiDirectoryTree).focus()
        await pilot.press(*"plan")
        await settle(pilot)
        node = app.query_one(AsciiDirectoryTree).cursor_node
        assert node is not None and isinstance(node.label, Text)
        assert any(
            isinstance(span.style, Style)
            and span.style.bold
            and _hex(span.style) == "#ffff00"
            and (span.start, span.end) == (0, 4)
            for span in node.label.spans
        )


# --- "edit theme" -------------------------------------------------------------


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


def _open_paths(app: VgNotebookApp) -> list[Path]:
    return [e.file_path.resolve() for e in app.query(EditorTextArea) if e.file_path is not None]


async def test_edit_theme_creates_the_user_theme(tmp_path, monkeypatch):
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await app.run_action("edit_theme")
        await settle(pilot, 3)
        path = (tmp_path / "theme.json").resolve()
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data == {"palette": DEFAULT_PALETTE}
        assert len(data["palette"]) == 14
        assert _open_paths(app) == [path]
        assert "Theme changes apply after restarting" in notes


async def test_edit_theme_keeps_an_existing_user_theme(tmp_path, monkeypatch):
    path = tmp_path / "theme.json"
    original = b'{"markdown": {"heading1": "bold #00ff00"}}\r\n'
    path.write_bytes(original)
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await app.run_action("edit_theme")
        await settle(pilot, 3)
        assert path.read_bytes() == original
        assert _open_paths(app) == [path.resolve()]
        assert "Theme changes apply after restarting" in notes
        # Running it again focuses the same tab instead of opening another one
        await app.run_action("edit_theme")
        await settle(pilot, 3)
        assert _open_paths(app) == [path.resolve()]


async def test_edit_theme_write_error(tmp_path, monkeypatch):
    def fail(*_args, **_kwargs):
        raise OSError("read-only file system")

    monkeypatch.setattr("vg_notebook.app.atomic_write_text", fail)
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await app.run_action("edit_theme")
        await settle(pilot, 3)
        assert not (tmp_path / "theme.json").exists()
        assert _open_paths(app) == []
        assert any("Could not create theme.json" in note for note in notes)


async def test_edit_theme_from_the_command_palette(tmp_path):
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        await pilot.press("ctrl+p")
        await settle(pilot)
        await pilot.press(*"edit theme")
        await settle(pilot, 3)
        await pilot.press("enter")
        await settle(pilot, 3)
        assert _open_paths(app) == [(tmp_path / "theme.json").resolve()]
