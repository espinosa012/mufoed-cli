"""word-wrap: Alt+Z toggles soft wrap; prose wraps by default, code and CSV text do not."""

from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editing.languages import PLAIN_TEXT, REGISTRY
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor, CsvRawEditor

LONG = "palabra " * 40


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def test_registry_defaults():
    wrapping = {support.name for support in REGISTRY if support.soft_wrap}
    assert wrapping == {"markdown"}
    assert PLAIN_TEXT.soft_wrap


def test_editor_defaults_by_language():
    assert EditorTextArea("x", language="markdown").soft_wrap
    assert EditorTextArea("x").soft_wrap
    assert not EditorTextArea("x", language="python").soft_wrap
    assert not EditorTextArea("x", language="json").soft_wrap
    assert not CsvRawEditor("a,b").soft_wrap


class _Harness(App):
    def __init__(self, editor: EditorTextArea):
        super().__init__()
        self.editor = editor
        self.notes: list[str] = []

    def compose(self) -> ComposeResult:
        yield self.editor

    def on_mount(self) -> None:
        self.editor.focus()

    def notify(self, message, **_kwargs) -> None:  # type: ignore[override]
        self.notes.append(str(message))


async def test_alt_z_toggles_without_changing_the_text():
    editor = EditorTextArea(LONG, language="markdown")
    app = _Harness(editor)
    async with app.run_test(size=(60, 20)) as pilot:
        await _wait(pilot)
        assert editor.wrapped_document.height > 1
        await pilot.press("alt+z")
        await _wait(pilot)
        assert not editor.soft_wrap
        assert editor.wrapped_document.height == 1
        assert editor.text == LONG
        assert app.notes == ["Word wrap off"]
        await pilot.press("alt+z")
        await _wait(pilot)
        assert editor.soft_wrap
        assert app.notes == ["Word wrap off", "Word wrap on"]


async def test_language_change_keeps_the_choice(tmp_path: Path):
    editor = EditorTextArea("x", language="python")
    app = _Harness(editor)
    async with app.run_test() as pilot:
        await _wait(pilot)
        await pilot.press("alt+z")
        await _wait(pilot)
        assert editor.soft_wrap
        editor.set_language_for_path(tmp_path / "a.json")
        assert editor.soft_wrap


async def test_csv_text_view_and_table(tmp_path: Path):
    path = tmp_path / "d.csv"
    path.write_text("h1,h2\n" + ",".join(["x" * 60, "y" * 60]) + "\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        content = app.tab_manager.get_current_content()
        assert isinstance(content, CsvEditor)
        # The table has no text to wrap: nothing happens.
        await app.run_action("toggle_word_wrap")
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        raw = content.raw_editor
        assert raw is not None and not raw.soft_wrap
        await pilot.press("alt+z")
        await _wait(pilot)
        assert raw.soft_wrap


async def test_palette_action_on_the_active_editor(tmp_path: Path):
    path = tmp_path / "b.py"
    path.write_text(LONG + "\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        assert not editor.soft_wrap
        await app.run_action("toggle_word_wrap")
        await _wait(pilot)
        assert editor.soft_wrap
