"""Bundled themes and choosing one with "base" (openspec change theme-presets)."""

from __future__ import annotations

import json
from pathlib import Path

from rich.style import Style
from textual.app import App, ComposeResult

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.theme import build_app_theme
from vg_notebook.theme.defaults import DEFAULT_PALETTE, THEME_SCOPES
from vg_notebook.theme.loader import ThemeLoader, available_themes, theme_file
from vg_notebook.theme.parser import StyleParser, is_hex_color, resolve_color
from vg_notebook.ui.commands import ThemeSelected, theme_select_provider

HARBOR = {
    "background": "#002b5b",
    "panel": "#2d4059",
    "selection": "#2d4059",
    "orange": "#f07b3f",
    "pink": "#ea5455",
    "red": "#ea5455",
    "foreground": "#f9f5eb",
}


def _hex(style: Style | None) -> str | None:
    assert style is not None
    return style.color.name if style.color is not None else None


def _write(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class _Harness(App):
    def __init__(self, editor: EditorTextArea) -> None:
        super().__init__()
        self.editor = editor

    def compose(self) -> ComposeResult:
        yield self.editor


# --- Bundled themes -------------------------------------------------------------


def test_bundled_themes():
    assert available_themes() == ["dracula", "harbor"]


def test_harbor_palette(tmp_path):
    _write(tmp_path / "theme.json", {"base": "harbor"})
    loader = ThemeLoader()
    palette = loader.palette()
    for name, color in HARBOR.items():
        assert palette[name] == color, name
    assert build_app_theme(loader).primary == "#f07b3f"
    assert build_app_theme(loader).accent == "#ea5455"


def test_every_bundled_theme_is_complete():
    for name in available_themes():
        raw = json.loads(theme_file(name).read_text(encoding="utf-8"))
        palette = raw["palette"]
        assert list(palette) == list(DEFAULT_PALETTE), name
        assert all(is_hex_color(color) for color in palette.values()), name
        for role, value in raw["ui"].items():
            assert resolve_color(value, palette) is not None, (name, role)
        for scope in THEME_SCOPES:
            for token, value in raw[scope].items():
                assert "#" not in json.dumps(value), (name, scope, token)
                if isinstance(value, list):
                    assert all(resolve_color(item, palette) for item in value), (name, token)
                else:
                    assert StyleParser.try_parse(value, palette) is not None, (name, token)


def test_bundled_themes_share_their_tokens():
    tokens = {
        name: {
            k: v
            for k, v in json.loads(theme_file(name).read_text(encoding="utf-8")).items()
            if k not in ("palette", "ui")
        }
        for name in available_themes()
    }
    assert tokens["harbor"] == tokens["dracula"]


# --- Choosing with "base" -------------------------------------------------------


def test_dracula_without_base(tmp_path):
    loader = ThemeLoader()
    assert loader.base_name == "dracula"
    assert loader.theme_path == theme_file("dracula")
    assert loader.palette() == DEFAULT_PALETTE


async def test_choosing_harbor(tmp_path):
    _write(tmp_path / "theme.json", {"base": "harbor"})
    assert build_app_theme().background == "#002b5b"
    editor = EditorTextArea("# hola\n", file_path=tmp_path / "a.md")
    async with _Harness(editor).run_test() as pilot:
        await settle(pilot)
        assert editor._theme.base_style.bgcolor is not None
        assert editor._theme.base_style.bgcolor.name == "#002b5b"
        assert _hex(editor._theme.syntax_styles["heading1"]) == "#ea5455"


def test_base_and_user_palette(tmp_path):
    _write(tmp_path / "theme.json", {"base": "harbor", "palette": {"pink": "#ff0000"}})
    loader = ThemeLoader()
    assert _hex(loader.styles_for("markdown")["heading1"]) == "#ff0000"
    assert loader.palette()["background"] == "#002b5b"


def test_unknown_base_falls_back_to_dracula(tmp_path):
    _write(tmp_path / "theme.json", {"base": "nope"})
    loader = ThemeLoader()
    assert loader.base_name == "dracula"
    assert loader.palette() == DEFAULT_PALETTE


def test_base_that_is_not_a_string(tmp_path):
    _write(tmp_path / "theme.json", {"base": ["harbor"]})
    assert ThemeLoader().base_name == "dracula"


def test_base_in_a_flat_theme(tmp_path):
    _write(tmp_path / "theme.json", {"base": "harbor", "heading_1": "bold #00ff00"})
    loader = ThemeLoader()
    assert loader.palette()["background"] == "#002b5b"
    assert _hex(loader.styles_for("markdown")["heading1"]) == "#00ff00"
    assert "base" not in loader.load()


def test_explicit_theme_path_ignores_base(tmp_path):
    _write(tmp_path / "theme.json", {"base": "harbor"})
    loader = ThemeLoader(theme_file("dracula"))
    assert loader.palette()["background"] == DEFAULT_PALETTE["background"]


# --- "select theme" -------------------------------------------------------------


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


async def _choose(app: VgNotebookApp, pilot, name: str) -> None:
    app.post_message(ThemeSelected(name))
    await settle(pilot, 3)


def test_theme_list_marks_the_current_one():
    provider = theme_select_provider(["dracula", "harbor"], "harbor")
    assert provider.themes == ("dracula", "harbor")
    assert provider.label("harbor") == "harbor (current)"
    assert provider.label("dracula") == "dracula"


async def test_select_theme_without_a_user_theme(tmp_path, monkeypatch):
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await _choose(app, pilot, "harbor")
        assert json.loads((tmp_path / "theme.json").read_text()) == {"base": "harbor"}
        assert notes == ["Theme harbor applies after restarting"]
    assert ThemeLoader().base_name == "harbor"


async def test_select_theme_keeps_the_rest(tmp_path, monkeypatch):
    _write(tmp_path / "theme.json", {"markdown": {"heading1": "bold #00ff00"}, "base": "dracula"})
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await _choose(app, pilot, "harbor")
        data = json.loads((tmp_path / "theme.json").read_text())
        assert data == {"base": "harbor", "markdown": {"heading1": "bold #00ff00"}}
        assert notes == ["Theme harbor applies after restarting"]


async def test_select_theme_warns_about_an_own_palette(tmp_path, monkeypatch):
    _write(tmp_path / "theme.json", {"palette": {"pink": "#ff0000"}})
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await _choose(app, pilot, "harbor")
        data = json.loads((tmp_path / "theme.json").read_text())
        assert data == {"base": "harbor", "palette": {"pink": "#ff0000"}}
        assert notes == [
            "Theme harbor applies after restarting",
            "theme.json has its own palette: its colours override harbor's",
        ]


async def test_select_theme_leaves_an_invalid_file_alone(tmp_path, monkeypatch):
    path = tmp_path / "theme.json"
    path.write_text("{no es json", encoding="utf-8")
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        await _choose(app, pilot, "harbor")
        assert path.read_text(encoding="utf-8") == "{no es json"
        assert notes == ["Could not update theme.json: not a JSON object"]


async def test_select_theme_from_the_command_palette(tmp_path):
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot)
        await pilot.press("ctrl+p")
        await settle(pilot)
        await pilot.press(*"select theme")
        await settle(pilot, 3)
        await pilot.press("enter")
        await settle(pilot, 3)
        await pilot.press(*"harbor")
        await settle(pilot, 3)
        await pilot.press("enter")
        await settle(pilot, 3)
        assert json.loads((tmp_path / "theme.json").read_text()) == {"base": "harbor"}
