"""Auto-pair scenarios per file kind (openspec change language-registry)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from textual.app import App, ComposeResult

from conftest import settle
from vg_notebook.editing.text_utils import TextUtils
from vg_notebook.editor import EditorTextArea

KEY = {
    "(": "left_parenthesis",
    ")": "right_parenthesis",
    "[": "left_square_bracket",
    '"': "quotation_mark",
    "'": "apostrophe",
}


class _Harness(App):
    def __init__(self, editor: EditorTextArea) -> None:
        super().__init__()
        self.editor = editor

    def compose(self) -> ComposeResult:
        yield self.editor


async def _type(
    name: str, text: str, *, initial: str = "", cursor=None, select=None
) -> EditorTextArea:
    editor = EditorTextArea(initial, file_path=Path(name))
    app = _Harness(editor)
    async with app.run_test() as pilot:
        editor.focus()
        await settle(pilot)
        if cursor is not None:
            editor.cursor_location = cursor
        if select is not None:
            editor.selection = select
        for ch in text:
            await pilot.press(KEY.get(ch, ch))
        await settle(pilot)
        editor._final = (editor.text, editor.cursor_location)  # type: ignore[attr-defined]
    return editor


async def test_parenthesis_in_txt():
    ed = await _type("a.txt", "(")
    assert ed._final == ("()", (0, 1))  # type: ignore[attr-defined]


async def test_apostrophe_in_markdown_is_not_doubled():
    ed = await _type("a.md", "don't")
    assert ed._final[0] == "don't"  # type: ignore[attr-defined]


async def test_single_quote_pairs_in_python():
    ed = await _type("a.py", "'")
    assert ed._final == ("''", (0, 1))  # type: ignore[attr-defined]


async def test_quote_after_letter_does_not_pair_in_python():
    ed = await _type("a.py", "it's")
    assert ed._final[0] == "it's"  # type: ignore[attr-defined]


async def test_closing_paren_is_skipped():
    ed = await _type("a.txt", "(a)")
    assert ed._final == ("(a)", (0, 3))  # type: ignore[attr-defined]


async def test_closing_quote_typed_by_hand_is_skipped():
    ed = await _type("a.md", '"', initial='"hola"', cursor=(0, 5))
    assert ed._final == ('"hola"', (0, 6))  # type: ignore[attr-defined]


async def test_wrap_selection_bracket_in_txt():
    ed = await _type("a.txt", "[", initial="abc", select=((0, 0), (0, 3)))
    assert ed._final[0] == "[abc]"  # type: ignore[attr-defined]


async def test_wrap_selection_single_quote_in_python():
    ed = await _type("a.py", "'", initial="abc", select=((0, 0), (0, 3)))
    assert ed._final[0] == "'abc'"  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("character", "key", "expected"),
    [
        ("a", "a", "a"),
        ("̀", "dead_grave", "`"),
        (None, "quotation_mark", '"'),
        (None, "apostrophe", "'"),
        (None, "grave_accent", "`"),
        (None, "dead_grave_accent", "`"),
        (None, "some_grave_variant", "`"),
        (None, "x", "x"),
        (None, "enter", None),
    ],
)
def test_typed_char(character, key, expected):
    event = SimpleNamespace(character=character, key=key)
    assert TextUtils.typed_char(event) == expected  # type: ignore[arg-type]
