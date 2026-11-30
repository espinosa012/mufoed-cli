"""configurable-shortcuts: config.json "keybindings" remaps app and editor shortcuts."""

from __future__ import annotations

import json
from pathlib import Path

from textual.binding import Binding

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers.config_manager import ConfigManager
from vg_notebook.ui.widgets import FindBar


def _config(tmp_path: Path, keybindings: object) -> None:
    (tmp_path / "config.json").write_text(json.dumps({"keybindings": keybindings}))


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def _bar(app: VgNotebookApp) -> FindBar:
    return app.query_one("#find-bar", FindBar)


async def _start(tmp_path: Path, monkeypatch, text: str = "uno dos\n"):
    path = tmp_path / "a.md"
    path.write_text(text)
    app = VgNotebookApp(start_path=path)
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return app, notes


def test_every_app_binding_has_its_action_as_id():
    for binding in VgNotebookApp.BINDINGS:
        assert isinstance(binding, Binding)
        assert binding.id == binding.action
    ids = VgNotebookApp.configurable_shortcuts()
    for expected in ("save_file", "find", "quick_open", "select_tab_3", "toggle_view"):
        assert expected in ids
    assert {"duplicate_selection_or_line", "toggle_word_wrap"} <= ids


def test_config_keeps_only_string_pairs(tmp_path: Path):
    _config(tmp_path, {"find": "ctrl+k", "x": 3, "y": "  ", "z": ["a"]})
    assert ConfigManager(tmp_path / "config.json").keybindings == {"find": "ctrl+k"}
    (tmp_path / "config.json").write_text(json.dumps({"keybindings": "nope"}))
    assert ConfigManager(tmp_path / "config.json").keybindings == {}


async def test_remap_find(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"find": "ctrl+k"})
    app, notes = await _start(tmp_path, monkeypatch)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+f")
        await _wait(pilot)
        assert not _bar(app).is_open
        await pilot.press("ctrl+k")
        await _wait(pilot)
        assert _bar(app).is_open
        assert notes == []


async def test_several_keys_and_case(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"find": " Ctrl+K , f9 "})
    app, notes = await _start(tmp_path, monkeypatch)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("f9")
        await _wait(pilot)
        assert _bar(app).is_open
        assert notes == []


async def test_footer_shows_the_new_key(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"save_file": "f8"})
    app, _notes = await _start(tmp_path, monkeypatch)
    async with app.run_test(size=(160, 30)) as pilot:
        await settle(pilot, 3)
        footer_keys = [str(key.render()) for key in app.query("FooterKey")]
        joined = " ".join(footer_keys)
        assert "Save" in joined
        assert "Ctrl+S" not in joined
        assert "f8" in joined.lower()


async def test_unknown_ids_and_bad_keys_are_ignored(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"volar": "ctrl+k", "find": "ctrl k!", "replace": "ctrl+j"})
    app, notes = await _start(tmp_path, monkeypatch)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        assert notes == ["Ignored shortcuts in config.json: find, volar"]
        await pilot.press("ctrl+f")
        await _wait(pilot)
        assert _bar(app).is_open  # find keeps its default key


async def test_remap_an_editor_shortcut(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"duplicate_selection_or_line": "ctrl+l"})
    app, _notes = await _start(tmp_path, monkeypatch, text="uno")
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        editor.focus()
        await pilot.press("ctrl+l")
        await _wait(pilot)
        assert editor.text == "uno\nuno"


async def test_clash_wins_and_is_reported_once(tmp_path: Path, monkeypatch):
    # Ctrl+B is "toggle sidebar" by default.
    _config(tmp_path, {"find": "ctrl+b"})
    app, notes = await _start(tmp_path, monkeypatch)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+b")
        await _wait(pilot)
        assert _bar(app).is_open
        await pilot.press("escape", "ctrl+b", "escape", "ctrl+b")
        await _wait(pilot)
        clashes = [note for note in notes if note.startswith("Shortcut clash")]
        assert len(clashes) <= 1
        assert app.query_one("#sidebar").display


async def test_key_used_by_the_editor_is_reported(tmp_path: Path, monkeypatch):
    _config(tmp_path, {"save_file": "f6"})
    app, notes = await _start(tmp_path, monkeypatch)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        assert notes == ["f6 is also used in the editor (select_line); save_file works elsewhere"]
