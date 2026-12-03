"""macos-option-shortcuts: Option works as Alt on macOS, Ctrl+T, and palette alternatives.

macOS is simulated by patching ``vg_notebook.editing.keys.is_macos`` (read on every call).
The characters are what Option+<letter> types when the terminal does not treat Option
as Meta (Terminal.app's default).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from textual.command import CommandList, CommandPalette
from textual.widgets import Input

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editing import keys
from vg_notebook.editing.keys import option_character_keys, platform_keymap, shortcut_label
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.ui.widgets import EditorTabPane, FindBar
from vg_notebook.ui.widgets.ascii_directory_tree import AsciiDirectoryTree


@pytest.fixture
def macos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(keys, "is_macos", lambda: True)


@pytest.fixture
def linux(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(keys, "is_macos", lambda: False)


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


async def _until(pilot, condition, tries: int = 100) -> None:
    for _ in range(tries):
        if condition():
            return
        await pilot.pause(0.02)
    raise AssertionError("condition never became true")


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text)
    return path


def _pane(app: VgNotebookApp) -> EditorTabPane:
    pane = app.tab_manager.get_current_tab_pane()
    assert pane is not None
    return pane


def _editor(app: VgNotebookApp) -> EditorTextArea:
    content = app.tab_manager.get_current_content()
    assert isinstance(content, EditorTextArea)
    return content


def _notes(app: VgNotebookApp, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


async def _palette(pilot, app: VgNotebookApp, command: str) -> None:
    """Run a command the way the user does: Ctrl+P, type its name, Enter."""
    await pilot.press("ctrl+p")
    await _until(pilot, lambda: isinstance(app.screen, CommandPalette))
    await pilot.press(*command)

    def first_hit_is_the_command() -> bool:
        hits = app.screen.query_one(CommandList)
        return hits.option_count > 0 and str(hits.get_option_at_index(0).prompt).startswith(command)

    await _until(pilot, first_hit_is_the_command)
    await pilot.press("enter")
    await _until(pilot, lambda: not isinstance(app.screen, CommandPalette))
    await _wait(pilot)


# ==================== Platform keys ====================


def test_nothing_extra_outside_macos(linux):
    assert platform_keymap() == {}
    assert option_character_keys() == frozenset()


def test_option_characters_on_macos(macos):
    assert platform_keymap() == {
        "toggle_split_preview": "alt+p,π",
        "toggle_word_wrap": "alt+z,Ω",
        "find_toggle_case": "alt+c,ç,copyright_sign",
        "find_replace_all": "alt+a,å",
    }
    assert option_character_keys() == {"π", "Ω", "ç", "copyright_sign", "å"}


def test_shortcut_labels():
    assert shortcut_label("Alt+Tab", macos=True) == "Option+Tab"
    assert shortcut_label("Alt+P", macos=True) == "Option+P"
    assert shortcut_label("Alt+Tab", macos=False) == "Alt+Tab"
    assert shortcut_label("Ctrl+T", macos=True) == "Ctrl+T"


# ==================== Option+P: split preview ====================


async def test_option_p_shows_the_split_preview_on_macos(tmp_path: Path, macos):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        await pilot.press("π")
        await _wait(pilot)
        assert _pane(app).split
        assert "π" not in editor.text
        assert app.focused is editor
        await pilot.press("π")
        await _wait(pilot)
        assert not _pane(app).split


async def test_option_p_from_the_explorer_on_macos(tmp_path: Path, macos):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        app.query_one(AsciiDirectoryTree).focus()
        await _wait(pilot)
        await pilot.press("π")
        await _wait(pilot)
        assert _pane(app).split


async def test_pi_is_text_outside_macos(tmp_path: Path, linux):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("π")
        await _wait(pilot)
        assert not _pane(app).split
        assert "π" in _editor(app).text


async def test_alt_p_still_works_on_macos(tmp_path: Path, macos):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        assert _pane(app).split


async def test_user_keybinding_drops_the_option_character(tmp_path: Path, macos):
    (tmp_path / "config.json").write_text(
        json.dumps({"keybindings": {"toggle_split_preview": "alt+p"}})
    )
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("π")
        await _wait(pilot)
        assert not _pane(app).split
        assert "π" in _editor(app).text
        await pilot.press("alt+p")
        await _wait(pilot)
        assert _pane(app).split


# ==================== Option+Z: word wrap ====================


async def test_option_z_toggles_word_wrap_on_macos(tmp_path: Path, macos, monkeypatch):
    app = VgNotebookApp(start_path=_write(tmp_path, "b.py", "x = 1\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        notes = _notes(app, monkeypatch)
        assert not editor.soft_wrap
        await pilot.press("Ω")
        await _wait(pilot)
        assert editor.soft_wrap
        assert editor.text == "x = 1\n"
        assert notes == ["Word wrap on"]


async def test_option_z_in_the_csv_text_view_on_macos(tmp_path: Path, macos):
    app = VgNotebookApp(start_path=_write(tmp_path, "datos.csv", "a,b\n1,2\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+t")
        await _wait(pilot)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, CsvEditor)
        raw = editor.raw_editor
        assert raw is not None and app.focused is raw
        assert not raw.soft_wrap
        await pilot.press("Ω")
        await _wait(pilot)
        assert raw.soft_wrap
        assert raw.text == "a,b\n1,2\n"


async def test_omega_is_text_outside_macos(tmp_path: Path, linux):
    app = VgNotebookApp(start_path=_write(tmp_path, "b.py", "x = 1\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        await pilot.press("Ω")
        await _wait(pilot)
        assert not editor.soft_wrap
        assert "Ω" in editor.text


# ==================== Option+C / Option+A: find bar ====================


async def _open_find(pilot, app: VgNotebookApp, *, replace: bool = False) -> FindBar:
    await pilot.press("ctrl+r" if replace else "ctrl+f")
    await _wait(pilot)
    bar = app.query_one("#find-bar", FindBar)
    assert bar.is_open
    return bar


@pytest.mark.parametrize("character", ["copyright_sign", "ç"])
async def test_option_c_toggles_case_on_macos(tmp_path: Path, macos, character: str):
    app = VgNotebookApp(start_path=_write(tmp_path, "t.txt", "Uno uno\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        bar = await _open_find(pilot, app)
        await pilot.press(*"uno")
        await _wait(pilot)
        assert len(bar.matches) == 2
        await pilot.press(character)
        await _wait(pilot)
        assert bar.case_sensitive
        assert len(bar.matches) == 1
        assert bar.query_one("#find-input", Input).value == "uno"


async def test_option_a_replaces_all_on_macos(tmp_path: Path, macos):
    app = VgNotebookApp(start_path=_write(tmp_path, "t.txt", "uno dos uno\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        await _open_find(pilot, app, replace=True)
        await pilot.press(*"uno", "tab", "1", "å")
        await _wait(pilot)
        assert _editor(app).text == "1 dos 1\n"


async def test_option_characters_are_text_in_the_find_bar_outside_macos(tmp_path: Path, linux):
    app = VgNotebookApp(start_path=_write(tmp_path, "t.txt", "ça va\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        bar = await _open_find(pilot, app)
        await pilot.press("ç")
        await _wait(pilot)
        assert bar.query_one("#find-input", Input).value == "ç"
        assert not bar.case_sensitive
        assert len(bar.matches) == 1


# ==================== Footer labels ====================


async def _footer_text(tmp_path: Path) -> str:
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(200, 30)) as pilot:
        await settle(pilot, 3)
        return " ".join(str(key.render()) for key in app.query("FooterKey"))


async def test_footer_says_option_on_macos(tmp_path: Path, macos):
    footer = await _footer_text(tmp_path)
    assert "Option+Tab" in footer
    assert "Alt+Tab" not in footer
    assert "Ctrl+T" in footer


async def test_footer_says_alt_outside_macos(tmp_path: Path, linux):
    footer = await _footer_text(tmp_path)
    assert "Alt+Tab" in footer
    assert "Option" not in footer
    assert "Ctrl+T" in footer


# ==================== Ctrl+T ====================


async def test_ctrl_t_toggles_the_markdown_preview(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        await pilot.press("ctrl+t")
        await _wait(pilot)
        assert _pane(app).previewing
        await pilot.press("ctrl+t")
        await _wait(pilot)
        assert not _pane(app).previewing
        assert app.focused is editor
        assert editor.text == "# Hola\n"


async def test_ctrl_t_toggles_the_csv_views(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "datos.csv", "a,b\n1,2\n"))
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, CsvEditor)
        assert editor.current_view == "grid"
        await pilot.press("ctrl+t")
        await _wait(pilot)
        assert editor.current_view == "raw"
        assert app.focused is editor.raw_editor
        await pilot.press("ctrl+t")
        await _wait(pilot)
        assert editor.current_view == "grid"


# ==================== Palette alternatives ====================


async def test_palette_toggle_view(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await _palette(pilot, app, "toggle view")
        assert _pane(app).previewing


async def test_palette_toggle_focus(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        assert app.focused is editor
        await _palette(pilot, app, "toggle focus")
        assert isinstance(app.focused, AsciiDirectoryTree)
        await _palette(pilot, app, "toggle focus")
        assert app.focused is editor


async def test_palette_insert_row(tmp_path: Path):
    path = _write(tmp_path, "datos.csv", "a,b\n1,2\n3,4\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, CsvEditor)
        grid = editor.grid
        assert grid is not None and grid.cursor_coordinate.row == 0
        await _palette(pilot, app, "insert row")
        assert grid.row_count == 3
        assert grid.get_row_values(1) == ["", ""]
        assert grid.cursor_coordinate.row == 1
        assert app.focused is grid


async def test_palette_insert_row_outside_a_table(tmp_path: Path, monkeypatch):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        await _palette(pilot, app, "insert row")
        assert notes == ["Insert row works in a CSV table"]
        assert _editor(app).text == "# Hola\n"
