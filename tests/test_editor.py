from pathlib import Path

import pytest
from textual.app import App, ComposeResult
from textual.coordinate import Coordinate
from rich.text import Text

from editor import CsvViewer, EditorTextArea


class _EditorHarnessApp(App):
    def __init__(self, editor: EditorTextArea):
        super().__init__()
        self._editor = editor

    def compose(self) -> ComposeResult:
        yield self._editor

    def on_mount(self) -> None:
        self._editor.focus()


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
        assert EditorTextArea("", file_path=Path("test.env")).language == "env"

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
        assert EditorTextArea._is_env_filename("test.env") is True
        assert EditorTextArea._is_env_filename("notes.env") is True
        assert EditorTextArea._is_env_filename("env") is False
        assert EditorTextArea._is_env_filename("notes.env.txt") is False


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

    def test_ctrl_d_binding_present(self):
        keys = [binding.key for binding in EditorTextArea.BINDINGS]
        assert "ctrl+d" in keys


class TestCsvUndoRedo:
    @pytest.mark.asyncio
    async def test_csv_undo_redo_single_cell(self):
        class _App(App):
            def compose(self) -> ComposeResult:
                yield CsvViewer([["h1", "h2"], ["a", "b"]])

            def on_mount(self) -> None:
                self.query_one(CsvViewer).focus()

        app = _App()
        async with app.run_test() as pilot:
            await pilot.pause()
            viewer = app.query_one(CsvViewer)
            viewer.cursor_coordinate = Coordinate(0, 0)
            viewer._start_edit(initial="z")
            viewer._commit_edit()

            row_key = viewer._row_locations.get_key(0)
            col_key = viewer._column_locations.get_key(0)
            cell = viewer.get_cell(row_key, col_key)
            assert isinstance(cell, Text)
            assert cell.plain == "z"

            viewer.action_undo()
            cell = viewer.get_cell(row_key, col_key)
            assert isinstance(cell, Text)
            assert cell.plain == "a"

            viewer.action_redo()
            cell = viewer.get_cell(row_key, col_key)
            assert isinstance(cell, Text)
            assert cell.plain == "z"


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


class TestMarkdownFenceAssist:
    def test_should_expand_markdown_fence_true(self):
        editor = EditorTextArea("``", language="markdown")
        assert editor._should_expand_markdown_fence("``", 2) is True

    def test_should_expand_markdown_fence_false_with_prefix_text(self):
        editor = EditorTextArea("x``", language="markdown")
        assert editor._should_expand_markdown_fence("x``", 3) is False

    def test_should_expand_markdown_fence_false_with_suffix_text(self):
        editor = EditorTextArea("``x", language="markdown")
        assert editor._should_expand_markdown_fence("``x", 2) is False

    @pytest.mark.asyncio
    async def test_markdown_fence_expands_via_keyboard_event(self):
        editor = EditorTextArea("", language="markdown")

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("grave_accent", "grave_accent", "grave_accent")

        assert editor.text == "```\n\n```"
        assert editor.cursor_location == (1, 0)

    def test_typed_char_fallback_for_dead_grave(self):
        editor = EditorTextArea("", language="markdown")

        class E:
            character = None
            key = "dead_grave"

        assert editor._typed_char_from_event(E()) == "`"

    def test_typed_char_fallback_for_combining_grave_character(self):
        editor = EditorTextArea("", language="markdown")

        class E:
            character = "\u0300"
            key = "unknown"

        assert editor._typed_char_from_event(E()) == "`"

    def test_typed_char_fallback_for_unknown_grave_named_key(self):
        editor = EditorTextArea("", language="markdown")

        class E:
            character = None
            key = "dead_grave_something"

        assert editor._typed_char_from_event(E()) == "`"


class TestEditorValidIds:
    def test_editor_id_must_be_valid_identifier(self):
        editor = EditorTextArea("text", _id="valid-id")
        assert editor.id == "valid-id"

    def test_editor_id_with_dot_raises(self):
        with pytest.raises(Exception):
            EditorTextArea("text", _id="bad.id")

    def test_editor_id_with_hyphens_ok(self):
        editor = EditorTextArea("text", _id="my-editor-1")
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

    def test_wrap_selection_with_parentheses(self):
        editor = EditorTextArea("hello world")
        editor.selection = ((0, 0), (0, 5))
        editor._wrap_selection_with_pair((0, 0), (0, 5), "(", ")")
        assert editor.text == "(hello) world"
        assert editor.selection == ((0, 1), (0, 6))

    def test_wrap_selection_with_quotes(self):
        editor = EditorTextArea("hello")
        editor.selection = ((0, 0), (0, 5))
        editor._wrap_selection_with_pair((0, 0), (0, 5), '"', '"')
        assert editor.text == '"hello"'
        assert editor.selection == ((0, 1), (0, 6))

    def test_wrap_selection_with_reverse_selection_order(self):
        editor = EditorTextArea("hello world")
        editor.selection = ((0, 5), (0, 0))
        editor._wrap_selection_with_pair((0, 5), (0, 0), '"', '"')
        assert editor.text == '"hello" world'
        assert editor.selection == ((0, 1), (0, 6))

    def test_advance_location_multiline(self):
        editor = EditorTextArea("", language="markdown")
        assert editor._advance_location((2, 3), "ab\ncd") == (3, 2)

    def test_ordered_locations(self):
        editor = EditorTextArea("", language="markdown")
        assert editor._ordered_locations((2, 5), (1, 3)) == ((1, 3), (2, 5))


class TestDuplicateSelectionOrLine:
    def test_duplicate_line_without_selection(self):
        editor = EditorTextArea("alpha\nbeta")
        editor.cursor_location = (0, 2)
        editor.selection = ((0, 2), (0, 2))

        editor.action_duplicate_selection_or_line()

        assert editor.text == "alpha\nalpha\nbeta"
        assert editor.cursor_location == (1, 2)

    def test_duplicate_selection(self):
        editor = EditorTextArea("hello world")
        editor.selection = ((0, 0), (0, 5))

        editor.action_duplicate_selection_or_line()

        assert editor.text == "hellohello world"
        assert editor.selection == ((0, 5), (0, 10))


class TestJsonEditingAssist:
    def test_json_key_closing_quote_detected(self):
        editor = EditorTextArea('{"name"', language="json")
        line = '  "name"'
        assert editor._is_json_key_closing_quote(line, line.index('"', 3), '"') is True

    def test_json_key_closing_quote_not_detected_for_value(self):
        editor = EditorTextArea('{"name": "john"}', language="json")
        line = '  "name": "john"'
        assert editor._is_json_key_closing_quote(line, line.rfind('"'), '"') is False

    def test_json_key_closing_single_quote_detected(self):
        editor = EditorTextArea("{'name'", language="json")
        line = "  'name'"
        assert editor._is_json_key_closing_quote(line, line.rfind("'"), "'") is True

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

    def test_json_comma_on_enter_added_for_non_empty_line(self):
        editor = EditorTextArea("value", language="json")
        line = "  value"
        assert editor._should_insert_json_comma_on_enter(line, len(line)) is True

    def test_json_comma_on_enter_added_for_key_with_no_value(self):
        editor = EditorTextArea('  "name":', language="json")
        line = '  "name":'
        assert editor._should_insert_json_comma_on_enter(line, len(line)) is True

    def test_typed_char_from_event_key_fallback_map(self):
        editor = EditorTextArea("", language="json")

        class E:
            character = None
            key = "quotation_mark"

        assert editor._typed_char_from_event(E()) == '"'

    def test_line_indent_helper(self):
        editor = EditorTextArea("", language="json")
        assert editor._line_indent("    key") == "    "
        assert editor._line_indent("key") == ""

    def test_json_block_indentation_helper(self):
        editor = EditorTextArea("", language="json")
        base, inner = editor._json_block_indentation("    line")
        assert base == "    "
        assert inner == "        "

    def test_manual_json_closing_quote_needs_colon(self):
        editor = EditorTextArea("", language="json")
        line = '  "name'
        assert editor._should_insert_colon_on_manual_json_closing_quote(line, len(line), '"') is True

    def test_manual_json_closing_quote_no_colon_for_value(self):
        editor = EditorTextArea("", language="json")
        line = '  "name": "john'
        assert editor._should_insert_colon_on_manual_json_closing_quote(line, len(line), '"') is False

    def test_manual_json_closing_single_quote_needs_colon(self):
        editor = EditorTextArea("", language="json")
        line = "  'name"
        assert editor._should_insert_colon_on_manual_json_closing_quote(line, len(line), "'") is True

    def test_json_prefix_allows_key_after_open_brace(self):
        editor = EditorTextArea("", language="json")
        assert editor._json_prefix_allows_key("{") is True
        assert editor._json_prefix_allows_key("  {") is True

    def test_json_prefix_allows_key_after_comma(self):
        editor = EditorTextArea("", language="json")
        assert editor._json_prefix_allows_key('"a": 1,') is True

    def test_json_prefix_rejects_value_context(self):
        editor = EditorTextArea("", language="json")
        assert editor._json_prefix_allows_key('"a": ') is False

    def test_json_wrap_selection_should_insert_colon(self):
        editor = EditorTextArea("name", language="json")
        line = "name"
        assert editor._should_insert_colon_after_wrapped_json_selection(line, 0, 4, '"') is True

    def test_json_wrap_selection_should_not_insert_colon_for_blank(self):
        editor = EditorTextArea("    ", language="json")
        line = "    "
        assert editor._should_insert_colon_after_wrapped_json_selection(line, 0, 4, '"') is False

    def test_json_key_pair_with_colon_condition_true(self):
        editor = EditorTextArea("", language="json")
        line = "  "
        assert editor._should_insert_json_key_pair_with_colon(line, len(line), '"') is True

    def test_json_key_pair_with_colon_condition_false_in_value_context(self):
        editor = EditorTextArea("", language="json")
        line = '  "a": '
        assert editor._should_insert_json_key_pair_with_colon(line, len(line), '"') is False

    @pytest.mark.asyncio
    async def test_json_colon_inserted_via_keyboard_event(self):
        editor = EditorTextArea('  "name', language="json")
        editor.cursor_location = (0, len('  "name'))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("quotation_mark")

        assert editor.text == '  "name": '

    @pytest.mark.asyncio
    async def test_json_enter_adds_comma_via_keyboard_event(self):
        editor = EditorTextArea('  "name": 1', language="json")
        editor.cursor_location = (0, len('  "name": 1'))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")

        assert editor.text == '  "name": 1,\n  '

    @pytest.mark.asyncio
    async def test_json_enter_adds_comma_with_missing_value_via_keyboard_event(self):
        editor = EditorTextArea('  "name":', language="json")
        editor.cursor_location = (0, len('  "name":'))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")

        assert editor.text == '  "name":,\n  '

    @pytest.mark.asyncio
    async def test_json_quote_inserts_pair_and_colon_via_keyboard_event(self):
        editor = EditorTextArea("  ", language="json")
        editor.cursor_location = (0, 2)

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("quotation_mark")

        assert editor.text == '  "": '
        assert editor.cursor_location == (0, 3)

    @pytest.mark.asyncio
    async def test_json_wrap_selection_with_quotes_keeps_inner_selection_and_adds_colon(self):
        editor = EditorTextArea("name", language="json")
        editor.selection = ((0, 0), (0, 4))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("quotation_mark")

        assert editor.text == '"name": '
        assert editor.selection == ((0, 1), (0, 5))


class TestEnvEditingAssist:
    def test_env_equals_on_enter_detected_for_key_only(self):
        editor = EditorTextArea("API_KEY", language="env")
        line = "  API_KEY"
        assert editor._should_insert_env_equals_on_enter(line, len(line)) is True

    def test_env_equals_on_enter_detected_for_export_key(self):
        editor = EditorTextArea("export API_KEY", language="env")
        line = "export API_KEY"
        assert editor._should_insert_env_equals_on_enter(line, len(line)) is True

    def test_env_equals_on_enter_not_detected_when_has_equals(self):
        editor = EditorTextArea("API_KEY=value", language="env")
        line = "API_KEY=value"
        assert editor._should_insert_env_equals_on_enter(line, len(line)) is False

    def test_env_equals_on_enter_not_detected_for_comment(self):
        editor = EditorTextArea("# comment", language="env")
        line = "# comment"
        assert editor._should_insert_env_equals_on_enter(line, len(line)) is False

    def test_env_equals_on_space_detected_for_key_only(self):
        editor = EditorTextArea("TEST_KEY", language="env")
        line = "TEST_KEY"
        assert editor._should_insert_env_equals_on_space(line, len(line)) is True

    def test_env_equals_on_space_not_detected_with_existing_equals(self):
        editor = EditorTextArea("TEST_KEY=value", language="env")
        line = "TEST_KEY=value"
        assert editor._should_insert_env_equals_on_space(line, len(line)) is False

    @pytest.mark.asyncio
    async def test_env_enter_adds_equals_via_keyboard_event(self):
        editor = EditorTextArea("API_KEY", language="env")
        editor.cursor_location = (0, len("API_KEY"))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("enter")

        assert editor.text == "API_KEY=\n"

    @pytest.mark.asyncio
    async def test_env_space_adds_equals_via_keyboard_event(self):
        editor = EditorTextArea("TEST_KEY", language="env")
        editor.cursor_location = (0, len("TEST_KEY"))

        app = _EditorHarnessApp(editor)
        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("space")

        assert editor.text == "TEST_KEY="
        assert editor.cursor_location == (0, len("TEST_KEY="))
