from pathlib import Path

import pytest

from editor import EditorTextArea


class TestEditorTextAreaInit:
    def test_default_init(self):
        editor = EditorTextArea("hello")
        assert editor.text == "hello"
        assert editor.tab_behavior == "indent"
        assert editor.indent_type == "spaces"
        assert editor.file_path is None
        assert editor.dirty is False

    def test_init_with_file_path(self):
        p = Path("test.md")
        editor = EditorTextArea("# Hello", file_path=p)
        assert editor.file_path == p
        assert editor.language == "markdown"

    def test_language_detection_md(self):
        assert EditorTextArea("", file_path=Path("readme.md")).language == "markdown"

    def test_language_detection_py(self):
        assert EditorTextArea("", file_path=Path("app.py")).language == "python"

    def test_language_detection_json(self):
        assert EditorTextArea("", file_path=Path("data.json")).language == "json"

    def test_language_detection_yaml(self):
        assert EditorTextArea("", file_path=Path("config.yaml")).language == "yaml"
        assert EditorTextArea("", file_path=Path("config.yml")).language == "yaml"

    def test_language_detection_html(self):
        assert EditorTextArea("", file_path=Path("page.html")).language == "html"

    def test_language_detection_css(self):
        assert EditorTextArea("", file_path=Path("style.css")).language == "css"

    def test_language_detection_js(self):
        assert EditorTextArea("", file_path=Path("app.js")).language == "javascript"

    def test_language_detection_toml(self):
        assert EditorTextArea("", file_path=Path("pyproject.toml")).language == "toml"

    def test_language_detection_sh(self):
        assert EditorTextArea("", file_path=Path("script.sh")).language == "bash"

    def test_language_detection_sql(self):
        assert EditorTextArea("", file_path=Path("query.sql")).language == "sql"

    def test_language_detection_env(self):
        assert EditorTextArea("", file_path=Path(".env")).language == "env"
        assert EditorTextArea("", file_path=Path(".env.local")).language == "env"

    def test_language_detection_unknown(self):
        assert EditorTextArea("", file_path=Path("Makefile")).language is None

    def test_explicit_language_overrides_detection(self):
        editor = EditorTextArea("x = 1", file_path=Path("data.json"), language="python")
        assert editor.language == "python"

    def test_no_file_path_no_auto_language(self):
        editor = EditorTextArea("hello")
        assert editor.language is None

    def test_theme_registered(self):
        editor = EditorTextArea("hello")
        assert "vg_notebook" in editor.available_themes

    def test_theme_active(self):
        editor = EditorTextArea("hello")
        assert editor.theme == "vg_notebook"

    def test_set_language_for_saved_markdown_file(self):
        editor = EditorTextArea("# title", file_path=None, language=None)
        assert editor.language is None
        editor.set_language_for_path(Path("new-file.md"))
        assert editor.language == "markdown"

    def test_set_language_for_saved_python_file(self):
        editor = EditorTextArea("print('x')", file_path=None, language=None)
        assert editor.language is None
        editor.set_language_for_path(Path("script.py"))
        assert editor.language == "python"

    def test_set_language_for_saved_env_file(self):
        editor = EditorTextArea("A=1", file_path=None, language=None)
        assert editor.language is None
        editor.set_language_for_path(Path(".env"))
        assert editor.language == "env"

    def test_env_filename_detection_helper(self):
        assert EditorTextArea._is_env_filename(".env") is True
        assert EditorTextArea._is_env_filename(".env.prod") is True
        assert EditorTextArea._is_env_filename("env") is False
        assert EditorTextArea._is_env_filename("notes.env") is False


class TestEditorDirtyState:
    def test_initial_not_dirty(self):
        editor = EditorTextArea("initial text")
        assert editor.dirty is False

    def test_dirty_setter(self):
        editor = EditorTextArea("text")
        editor.dirty = True
        assert editor.dirty is True
        editor.dirty = False
        assert editor.dirty is False

    def test_initial_text_matches_content(self):
        editor = EditorTextArea("hello world")
        assert editor._initial_text == "hello world"

    def test_mark_saved_without_app(self):
        editor = EditorTextArea("original")
        editor._initial_text = "original"
        editor.dirty = True
        assert editor.dirty is True
        editor._initial_text = "new content"
        editor._dirty = False
        assert editor.dirty is False


class TestEditorTabBehavior:
    def test_tab_behavior_is_indent(self):
        editor = EditorTextArea("text")
        assert editor.tab_behavior == "indent"

    def test_indent_type_is_spaces(self):
        editor = EditorTextArea("text")
        assert editor.indent_type == "spaces"


class TestMarkdownListContinuation:
    def test_unordered_dash_continuation(self):
        editor = EditorTextArea("- item")
        assert editor._list_continuation_for_line("- item") == "- "

    def test_unordered_star_continuation(self):
        editor = EditorTextArea("* item")
        assert editor._list_continuation_for_line("* item") == "* "

    def test_ordered_dot_continuation(self):
        editor = EditorTextArea("1. item")
        assert editor._list_continuation_for_line("1. item") == "2. "

    def test_ordered_paren_continuation(self):
        editor = EditorTextArea("3) item")
        assert editor._list_continuation_for_line("3) item") == "4) "

    def test_respects_indentation(self):
        editor = EditorTextArea("    - item")
        assert editor._list_continuation_for_line("    - item") == "    - "

    def test_respects_indentation_ordered(self):
        editor = EditorTextArea("  9. item")
        assert editor._list_continuation_for_line("  9. item") == "  10. "

    def test_non_list_returns_none(self):
        editor = EditorTextArea("plain text")
        assert editor._list_continuation_for_line("plain text") is None

    def test_list_without_space_returns_none(self):
        editor = EditorTextArea("-item")
        assert editor._list_continuation_for_line("-item") is None


class TestMarkdownListExit:
    def test_empty_unordered_list_item_detected(self):
        editor = EditorTextArea("- ")
        assert editor._is_empty_list_item_line("- ") is True

    def test_empty_unordered_list_item_with_indent_detected(self):
        editor = EditorTextArea("  - ")
        assert editor._is_empty_list_item_line("  - ") is True

    def test_empty_ordered_list_item_detected(self):
        editor = EditorTextArea("3. ")
        assert editor._is_empty_list_item_line("3. ") is True

    def test_empty_ordered_list_item_paren_detected(self):
        editor = EditorTextArea("3) ")
        assert editor._is_empty_list_item_line("3) ") is True

    def test_non_empty_list_item_not_detected(self):
        editor = EditorTextArea("- item")
        assert editor._is_empty_list_item_line("- item") is False


class TestEditorValidIds:
    def test_editor_id_must_be_valid_identifier(self):
        editor = EditorTextArea("text", id="valid-id")
        assert editor.id == "valid-id"

    def test_editor_id_with_dot_raises(self):
        with pytest.raises(Exception):
            EditorTextArea("text", id="bad.id")

    def test_editor_id_with_hyphens_ok(self):
        editor = EditorTextArea("text", id="my-editor-1")
        assert editor.id == "my-editor-1"


class TestAutoClosePairs:
    def test_pairs_mapping_contains_brackets_and_quotes(self):
        pairs = EditorTextArea.AUTO_CLOSE_PAIRS
        assert pairs["("] == ")"
        assert pairs["["] == "]"
        assert pairs["{"] == "}"
        assert pairs['"'] == '"'
        assert pairs["'"] == "'"

    def test_delete_empty_pair_detection_parentheses(self):
        editor = EditorTextArea("()")
        assert editor._should_delete_empty_pair_on_backspace("()", 1) is True

    def test_delete_empty_pair_detection_brackets(self):
        editor = EditorTextArea("[]")
        assert editor._should_delete_empty_pair_on_backspace("[]", 1) is True

    def test_delete_empty_pair_detection_quotes(self):
        editor = EditorTextArea('""')
        assert editor._should_delete_empty_pair_on_backspace('""', 1) is True

    def test_delete_empty_pair_detection_false_with_content(self):
        editor = EditorTextArea("(a)")
        assert editor._should_delete_empty_pair_on_backspace("(a)", 2) is False

    def test_delete_empty_pair_detection_false_out_of_bounds(self):
        editor = EditorTextArea("()")
        assert editor._should_delete_empty_pair_on_backspace("()", 0) is False
        assert editor._should_delete_empty_pair_on_backspace("()", 2) is False


class TestJsonEditingAssist:
    def test_json_key_closing_quote_detected(self):
        editor = EditorTextArea('{"name"', language="json")
        line = '  "name"'
        assert editor._is_json_key_closing_quote(line, line.index('"', 3)) is True

    def test_json_key_closing_quote_not_detected_for_value(self):
        editor = EditorTextArea('{"name": "john"}', language="json")
        line = '  "name": "john"'
        assert editor._is_json_key_closing_quote(line, line.rfind('"')) is False

    def test_insert_json_colon_after_key(self):
        editor = EditorTextArea('"name"', language="json")
        editor.cursor_location = (0, 6)
        editor._insert_json_colon_after_key(0, 6)
        assert editor.text == '"name": '

    def test_insert_json_colon_does_not_duplicate(self):
        editor = EditorTextArea('"name": ', language="json")
        editor.cursor_location = (0, 6)
        editor._insert_json_colon_after_key(0, 6)
        assert editor.text == '"name": '

    def test_json_comma_on_enter_detected(self):
        editor = EditorTextArea('"name": "john"', language="json")
        line = '  "name": "john"'
        assert editor._should_insert_json_comma_on_enter(line, len(line)) is True

    def test_json_comma_on_enter_not_added_for_existing_comma(self):
        editor = EditorTextArea('"name": "john",', language="json")
        line = '  "name": "john",'
        assert editor._should_insert_json_comma_on_enter(line, len(line)) is False

    def test_json_comma_on_enter_not_added_for_brace(self):
        editor = EditorTextArea('{', language="json")
        line = "  {"
        assert editor._should_insert_json_comma_on_enter(line, len(line)) is False
