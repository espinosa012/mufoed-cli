import json
from pathlib import Path

from vg_notebook.theme.theme_manager import (
    DEFAULT_THEME,
    _parse_style_string,
    build_text_area_theme,
    load_theme,
)


class TestParseStyleString:
    def test_simple_color(self):
        s = _parse_style_string("cyan")
        assert s.color.name == "cyan"
        assert s.bold is False

    def test_bold_color(self):
        s = _parse_style_string("bold cyan")
        assert s.color.name == "cyan"
        assert s.bold is True

    def test_hex_color(self):
        s = _parse_style_string("#ff79c6")
        assert s.color is not None
        assert s.bold is False

    def test_bold_hex_color(self):
        s = _parse_style_string("bold #ff79c6")
        assert s.color is not None
        assert s.bold is True

    def test_italic_color(self):
        s = _parse_style_string("italic white")
        assert s.color.name == "white"
        assert s.italic is True

    def test_underline_color(self):
        s = _parse_style_string("underline cyan")
        assert s.underline is True

    def test_strikethrough_dim(self):
        s = _parse_style_string("strikethrough dim")
        assert s.strike is True
        assert s.dim is True

    def test_strike_keyword(self):
        s = _parse_style_string("strike dim")
        assert s.strike is True
        assert s.dim is True

    def test_bold_white(self):
        s = _parse_style_string("bold white")
        assert s.bold is True
        assert s.color.name == "white"

    def test_italic_dim(self):
        s = _parse_style_string("italic dim")
        assert s.italic is True
        assert s.dim is True
        assert s.color is None

    def test_single_modifier(self):
        s = _parse_style_string("bold")
        assert s.bold is True
        assert s.color is None

    def test_empty_string(self):
        s = _parse_style_string("")
        assert s.color is None
        assert s.bold is False


class TestLoadTheme:
    @staticmethod
    def _default_token_count() -> int:
        combined = {}
        combined.update(DEFAULT_THEME["common"])
        combined.update(DEFAULT_THEME["markdown"])
        combined.update(DEFAULT_THEME["json"])
        combined.update(DEFAULT_THEME["python"])
        combined.update(DEFAULT_THEME["shell"])
        combined.update(DEFAULT_THEME["env"])
        combined.update(DEFAULT_THEME["csv"])
        return len(combined)

    def test_default_theme_no_file(self):
        styles = load_theme(None)
        assert len(styles) == self._default_token_count()

    def test_none_path_loads_default_theme_file_when_present(self, tmp_path, monkeypatch):
        theme_data = {"json": {"json.label": "bold #123456"}}
        theme_file = tmp_path / "theme.json"
        theme_file.write_text(json.dumps(theme_data))

        monkeypatch.setattr(
            "vg_notebook.theme.loader.ThemeLoader._default_theme_path", lambda self=None: theme_file
        )

        styles = load_theme(None)
        assert styles["json.label"].bold is True

    def test_valid_theme_file(self, tmp_path):
        theme_data = {
            "markdown": {"heading_1": "bold #ff0000", "link.uri": "underline #00ff00"},
            "json": {"json.label": "bold #00ffff"},
            "env": {"env.key": "bold #ffb86c"},
        }
        theme_file = tmp_path / "theme.json"
        theme_file.write_text(json.dumps(theme_data))
        styles = load_theme(theme_file)
        assert styles["heading1"].bold is True
        assert styles["link.uri"].underline is True
        assert styles["json.label"].bold is True
        assert styles["env.key"].bold is True

    def test_missing_theme_file_falls_back(self, tmp_path):
        styles = load_theme(tmp_path / "nonexistent.json")
        assert len(styles) == self._default_token_count()

    def test_malformed_json_falls_back(self, tmp_path):
        theme_file = tmp_path / "bad.json"
        theme_file.write_text("{invalid json!!!")
        styles = load_theme(theme_file)
        assert len(styles) == self._default_token_count()

    def test_non_dict_json_falls_back(self, tmp_path):
        theme_file = tmp_path / "list.json"
        theme_file.write_text('["not", "a", "dict"]')
        styles = load_theme(theme_file)
        assert len(styles) == self._default_token_count()

    def test_partial_theme_merges_with_defaults(self, tmp_path):
        theme_data = {"markdown": {"heading_1": "bold #ff0000"}}
        theme_file = tmp_path / "partial.json"
        theme_file.write_text(json.dumps(theme_data))
        styles = load_theme(theme_file)
        assert styles["heading1"].bold is True
        assert "inline_code" in styles
        assert "json.label" in styles
        assert "env.key" in styles

    def test_existing_theme_file(self):
        project_theme = (
            Path(__file__).resolve().parent.parent / "src" / "vg_notebook" / "theme" / "theme.json"
        )
        if project_theme.exists():
            styles = load_theme(project_theme)
            assert "heading1" in styles
            assert "heading2" in styles
            assert "heading3" in styles
            assert "heading4" in styles
            assert "heading5" in styles
            assert "heading6" in styles
            assert "link.uri" in styles
            assert "json.label" in styles
            assert "json.null" in styles
            assert "env.key" in styles

    def test_all_default_keys_present(self):
        styles = load_theme(None)
        combined = {}
        combined.update(DEFAULT_THEME["common"])
        combined.update(DEFAULT_THEME["markdown"])
        combined.update(DEFAULT_THEME["json"])
        combined.update(DEFAULT_THEME["python"])
        combined.update(DEFAULT_THEME["shell"])
        combined.update(DEFAULT_THEME["env"])
        combined.update(DEFAULT_THEME["csv"])
        for key in combined:
            assert key in styles, f"Missing key: {key}"

    def test_tree_sitter_token_names(self):
        styles = load_theme(None)
        ts_tokens = [
            "heading1",
            "heading2",
            "heading3",
            "heading4",
            "heading5",
            "heading6",
            "heading1.marker",
            "heading2.marker",
            "heading3.marker",
            "heading4.marker",
            "heading5.marker",
            "heading6.marker",
            "bold",
            "italic",
            "strikethrough",
            "inline_code",
            "text.literal",
            "link.uri",
            "link.label",
            "list.marker",
            "punctuation.special",
            "punctuation.delimiter",
            "info_string",
            "string.escape",
            "json.label",
            "json.null",
            "env.key",
        ]
        for token in ts_tokens:
            assert token in styles, f"Missing tree-sitter token: {token}"

    def test_csv_palette_present(self):
        styles = load_theme(None)
        assert isinstance(styles.get("column_colors"), list)
        assert styles.get("header_active") is not None


class TestBuildTextAreaTheme:
    def test_theme_name(self):
        theme = build_text_area_theme(None)
        assert theme.name == "vg_notebook"

    def test_theme_has_syntax_styles(self):
        theme = build_text_area_theme(None, scope="markdown")
        assert len(theme.syntax_styles) >= 10

    def test_theme_base_style(self):
        theme = build_text_area_theme(None)
        assert theme.base_style is not None

    def test_theme_from_file(self, tmp_path):
        theme_data = {
            "markdown": {"heading_1": "bold #ff0000"},
            "json": {"json.label": "bold #00ffff"},
            "env": {"env.key": "bold #ffb86c"},
        }
        theme_file = tmp_path / "theme.json"
        theme_file.write_text(json.dumps(theme_data))
        for scope, token in (("markdown", "heading1"), ("json", "json.label"), ("env", "env.key")):
            theme = build_text_area_theme(theme_file, scope=scope)
            assert theme.name == f"vg_notebook-{scope}"
            assert token in theme.syntax_styles
        assert build_text_area_theme(theme_file, scope="markdown").syntax_styles["heading1"].bold

    def test_theme_missing_file_graceful(self):
        theme = build_text_area_theme(Path("/nonexistent/theme.json"))
        assert theme.name == "vg_notebook"
        assert len(theme.syntax_styles) > 0

    def test_dracula_heading_color(self):
        theme = build_text_area_theme(None, scope="markdown")
        assert theme.syntax_styles["heading1"].bold is True
