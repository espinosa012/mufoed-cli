"""Scoped, layered and fault-tolerant themes (openspec change scoped-themes)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from rich.style import Style
from textual.app import App, ComposeResult

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editing.languages import REGISTRY, support_for_language
from vg_notebook.editor import EditorTextArea
from vg_notebook.theme import build_text_area_theme, load_csv_theme
from vg_notebook.theme.defaults import DEFAULT_PALETTE, DEFAULT_THEME, THEME_SCOPES
from vg_notebook.theme.loader import ThemeLoader
from vg_notebook.theme.parser import StyleParser

PACKAGED_THEME = ThemeLoader._default_theme_path()


def _hex(style: Style | None) -> str | None:
    assert style is not None
    return style.color.name if style.color is not None else None


def _resolved(style: object) -> Style:
    """A default style string parsed with the default palette."""
    assert isinstance(style, str)
    return StyleParser.parse(style, DEFAULT_PALETTE)


def _write(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class _Harness(App):
    def __init__(self, editor: EditorTextArea) -> None:
        super().__init__()
        self.editor = editor

    def compose(self) -> ComposeResult:
        yield self.editor


async def _editor_styles(tmp_path: Path, name: str) -> dict[str, Style]:
    editor = EditorTextArea("x\n", file_path=tmp_path / name)
    async with _Harness(editor).run_test() as pilot:
        await settle(pilot)
        return dict(editor._theme.syntax_styles)


# --- Validation -------------------------------------------------------------


@pytest.mark.parametrize("value", ["bold notacolor", "on", "#12", 42, None, ["#ff0000"]])
def test_try_parse_rejects_invalid(value):
    assert StyleParser.try_parse(value) is None


def test_try_parse_accepts_valid():
    style = StyleParser.try_parse("bold underline #282a36 on #f1fa8c")
    assert style is not None and style.bold and _hex(style) == "#282a36"


def test_every_default_and_packaged_value_parses():
    packaged = json.loads(PACKAGED_THEME.read_text(encoding="utf-8"))
    for source in (DEFAULT_THEME, packaged):
        for scope in THEME_SCOPES:
            for token, value in source[scope].items():
                if token == "column_colors":
                    continue
                parsed = StyleParser.try_parse(value, DEFAULT_PALETTE)
                assert parsed is not None, (scope, token, value)


# --- Scopes -----------------------------------------------------------------


def test_scope_does_not_leak_into_other_languages(tmp_path):
    theme = _write(
        tmp_path / "pkg.json",
        {"common": {"boolean": "#ff79c6"}, "json": {"boolean": "#50fa7b"}},
    )
    loader = ThemeLoader(theme)
    assert _hex(loader.styles_for("json")["boolean"]) == "#50fa7b"
    assert _hex(loader.styles_for("python")["boolean"]) == "#ff79c6"
    assert _hex(loader.styles_for(None)["boolean"]) == "#ff79c6"


def test_unscoped_language_uses_common_only(tmp_path):
    theme = _write(tmp_path / "pkg.json", {"markdown": {"heading1": "bold #00ff00"}})
    styles = ThemeLoader(theme).styles_for(None)
    assert "heading1" not in styles
    assert "string" in styles


def test_unscoped_languages_keep_code_tokens():
    styles = ThemeLoader().styles_for(None)
    for token in ("keyword", "function", "comment", "string", "number", "boolean"):
        assert token in styles, token


def test_aliases_apply_within_scope(tmp_path):
    theme = _write(tmp_path / "pkg.json", {"markdown": {"h2": "bold #123456"}})
    assert _hex(ThemeLoader(theme).styles_for("markdown")["heading2"]) == "#123456"


def test_theme_scope_per_language():
    expected = {
        "markdown": "markdown",
        "json": "json",
        "python": "python",
        "bash": "shell",
        "env": "env",
    }
    for support in REGISTRY:
        assert support.theme_scope == expected.get(support.name), support.name
    assert support_for_language(None).theme_scope is None


def test_text_area_theme_is_named_per_scope():
    assert build_text_area_theme(scope="json").name == "vg_notebook-json"
    assert build_text_area_theme().name == "vg_notebook"


async def test_editor_boolean_per_language(tmp_path):
    _write(
        tmp_path / "theme.json",
        {"common": {"boolean": "#ff79c6"}, "json": {"boolean": "#50fa7b"}},
    )
    assert _hex((await _editor_styles(tmp_path, "a.json"))["boolean"]) == "#50fa7b"
    assert _hex((await _editor_styles(tmp_path, "a.py"))["boolean"]) == "#ff79c6"


async def test_editor_switching_language_switches_theme(tmp_path):
    editor = EditorTextArea("x\n", file_path=tmp_path / "a.md")
    async with _Harness(editor).run_test() as pilot:
        await settle(pilot)
        assert editor.theme == "vg_notebook-markdown"
        assert "heading1" in editor._theme.syntax_styles
        editor._apply_language("json")
        await settle(pilot)
        assert editor.theme == "vg_notebook-json"
        assert "heading1" not in editor._theme.syntax_styles


# --- Layers -----------------------------------------------------------------


def test_user_theme_in_working_directory_overrides_package(tmp_path):
    _write(tmp_path / "theme.json", {"markdown": {"heading1": "bold #00ff00"}})
    user = ThemeLoader().styles_for("markdown")
    package = ThemeLoader(user_theme_path=tmp_path / "missing.json").styles_for("markdown")
    assert _hex(user["heading1"]) == "#00ff00" and user["heading1"].bold
    assert {k: v for k, v in user.items() if k != "heading1"} == {
        k: v for k, v in package.items() if k != "heading1"
    }


def test_flat_user_theme_is_accepted(tmp_path):
    _write(tmp_path / "theme.json", {"h1": "bold #00ff00", "json.key": "#010203"})
    loader = ThemeLoader()
    assert _hex(loader.styles_for("markdown")["heading1"]) == "#00ff00"
    assert _hex(loader.styles_for("json")["json.label"]) == "#010203"


@pytest.mark.parametrize("content", ["{no es json", '["a", "b"]', ""])
def test_broken_user_theme_is_ignored(tmp_path, content):
    (tmp_path / "theme.json").write_text(content, encoding="utf-8")
    baseline = ThemeLoader(user_theme_path=tmp_path / "missing.json")
    assert ThemeLoader().styles_for("markdown") == baseline.styles_for("markdown")


def test_invalid_value_keeps_previous_layer(tmp_path):
    package = _write(tmp_path / "pkg.json", {"markdown": {"heading1": "bold #111111"}})
    user = _write(
        tmp_path / "user.json",
        {"markdown": {"heading1": "bold notacolor", "heading2": "bold #00ff00"}},
    )
    styles = ThemeLoader(package, user_theme_path=user).styles_for("markdown")
    assert _hex(styles["heading1"]) == "#111111"
    assert _hex(styles["heading2"]) == "#00ff00"


def test_invalid_package_value_keeps_default(tmp_path):
    package = _write(tmp_path / "pkg.json", {"common": {"string": 12, "number": "nope nope"}})
    styles = ThemeLoader(package).styles_for(None)
    assert styles["string"] == _resolved(DEFAULT_THEME["common"]["string"])
    assert styles["number"] == _resolved(DEFAULT_THEME["common"]["number"])


async def test_editor_opens_markdown_with_invalid_user_colour(tmp_path):
    _write(
        tmp_path / "theme.json",
        {"markdown": {"heading1": "bold notacolor", "heading2": "bold #00ff00"}},
    )
    styles = await _editor_styles(tmp_path, "a.md")
    packaged = ThemeLoader(user_theme_path=tmp_path / "missing.json").styles_for("markdown")
    assert styles["heading1"] == packaged["heading1"]
    assert _hex(styles["heading2"]) == "#00ff00"


async def test_app_opens_markdown_with_invalid_user_colour(tmp_path):
    _write(tmp_path / "theme.json", {"markdown": {"heading1": "bold notacolor"}})
    (tmp_path / "a.md").write_text("# hola\n", encoding="utf-8")
    app = VgNotebookApp(start_path=str(tmp_path / "a.md"))
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        editors = list(app.query(EditorTextArea))
        assert [e.file_path for e in editors] == [tmp_path / "a.md"]


# --- CSV --------------------------------------------------------------------


def test_csv_column_colors_drop_invalid(tmp_path):
    theme = _write(
        tmp_path / "pkg.json", {"csv": {"column_colors": ["#ff0000", "rojizo", "#00ff00"]}}
    )
    assert load_csv_theme(theme)["column_colors"] == ["#ff0000", "#00ff00"]


def test_csv_column_colors_all_invalid_keeps_previous_layer(tmp_path):
    package = _write(tmp_path / "pkg.json", {"csv": {"column_colors": ["#ff0000", "#00ff00"]}})
    _write(tmp_path / "theme.json", {"csv": {"column_colors": ["rojizo", 3]}})
    assert load_csv_theme(package)["column_colors"] == ["#ff0000", "#00ff00"]


def test_csv_invalid_header_style_keeps_default(tmp_path):
    _write(tmp_path / "theme.json", {"csv": {"header_active": "bold notacolor"}})
    header = load_csv_theme()["header_active"]
    assert header == _resolved(DEFAULT_THEME["csv"]["header_active"])
