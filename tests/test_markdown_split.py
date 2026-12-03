"""markdown-split-preview: Alt+P shows a Markdown tab's text and live preview side by side."""

from __future__ import annotations

import json
import time
from pathlib import Path

from textual.widgets import Static

from conftest import settle
from vg_notebook.app import SPLIT_REFRESH_SECONDS, VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.ui.widgets import EditorTabPane, FindBar, MarkdownPreview


def _pane(app: VgNotebookApp) -> EditorTabPane:
    pane = app.tab_manager.get_current_tab_pane()
    assert pane is not None
    return pane


def _editor(app: VgNotebookApp) -> EditorTextArea:
    content = app.tab_manager.get_current_content()
    assert isinstance(content, EditorTextArea)
    return content


def _preview(app: VgNotebookApp) -> MarkdownPreview:
    preview = _pane(app).preview
    assert preview is not None
    return preview


def _rendered(preview: MarkdownPreview) -> str:
    return preview.rendered_text()


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


async def _after_refresh(pilot) -> None:
    await pilot.pause(SPLIT_REFRESH_SECONDS + 0.2)
    await _wait(pilot)


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text)
    return path


async def test_toggle_side_by_side_and_back(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        await pilot.press("alt+p")
        await _wait(pilot)
        pane = _pane(app)
        preview = _preview(app)
        assert pane.split and not pane.previewing and pane.has_class("-split")
        assert editor.display and app.focused is editor
        # Side by side: the preview starts where the editor ends, both about half the width.
        assert preview.region.x >= editor.region.right - 1
        assert abs(preview.outer_size.width - editor.outer_size.width) <= 2
        assert "Hola" in _rendered(preview)
        await pilot.press("alt+p")
        await _wait(pilot)
        assert not pane.split and pane.preview is None and not pane.has_class("-split")
        assert not app.query(MarkdownPreview)
        assert app.focused is editor


async def test_live_while_typing(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", ""))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        await pilot.press(*"# Nuevo")
        await _after_refresh(pilot)
        preview = _preview(app)
        assert preview.text == "# Nuevo"
        assert "Nuevo" in _rendered(preview)
        assert _editor(app).dirty


async def test_edits_are_debounced(tmp_path: Path, monkeypatch):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", ""))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        preview = _preview(app)
        renders: list[str] = []
        original = preview.update_text
        monkeypatch.setattr(preview, "update_text", lambda t: (renders.append(t), original(t)))
        await pilot.press(*"abcdef")
        await _after_refresh(pilot)
        # Keys closer than the pause render once (the first test key can be slow).
        assert renders[-1] == "abcdef" and len(renders) <= 2


async def test_find_status_and_save_work(tmp_path: Path):
    path = _write(tmp_path, "notas.md", "uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p", "x")
        await _wait(pilot)
        status = str(app.query_one("#status-bar", Static).render())
        assert status.startswith("Ln 1, Col 2")
        await pilot.press("ctrl+s")
        await _wait(pilot)
        assert path.read_text() == "xuno\n"
        await pilot.press("ctrl+f")
        await _wait(pilot)
        bar = app.query_one(FindBar)
        assert bar.display and bar.target is _editor(app)


async def test_ctrl_comma_leaves_the_text_alone(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        pane = _pane(app)
        assert not pane.split and pane.preview is None
        assert _editor(app).display and app.focused is _editor(app)


async def test_from_the_full_preview(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        assert _pane(app).previewing
        await pilot.press("alt+p")
        await _wait(pilot)
        pane = _pane(app)
        assert pane.split and not pane.previewing
        assert len(app.query(MarkdownPreview)) == 1
        assert _editor(app).display and app.focused is _editor(app)


async def test_not_markdown(tmp_path: Path):
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.txt", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        pane = _pane(app)
        assert not pane.split and pane.preview is None


async def test_preview_follows_the_cursor(tmp_path: Path):
    text = "".join(f"# Título {n}\n\nPárrafo {n}.\n\n" for n in range(60))
    app = VgNotebookApp(start_path=_write(tmp_path, "largo.md", text))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot, 15)
        preview = _preview(app)
        assert preview.max_scroll_y > 0 and preview.scroll_y == 0
        editor = _editor(app)
        editor.cursor_location = (editor.document.line_count - 1, 0)
        await _wait(pilot, 10)
        assert preview.scroll_y == preview.max_scroll_y
        editor.cursor_location = (editor.document.line_count // 2, 0)
        await _wait(pilot, 10)
        assert 0 < preview.scroll_y < preview.max_scroll_y


async def test_reload_keeps_the_split(tmp_path: Path):
    path = _write(tmp_path, "notas.md", "# Uno\n")
    app = VgNotebookApp(start_path=path)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("alt+p")
        await _wait(pilot)
        await app._reload_tab(path.resolve(), notify=False)
        await _wait(pilot)
        pane = _pane(app)
        assert pane.split and isinstance(pane.children[0], EditorTextArea)
        assert pane.children[1] is pane.preview


async def test_shortcut_can_be_remapped(tmp_path: Path):
    keymap = {"keybindings": {"toggle_split_preview": "f9"}}
    (tmp_path / "config.json").write_text(json.dumps(keymap))
    app = VgNotebookApp(start_path=_write(tmp_path, "notas.md", "# Hola\n"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(pilot, 3)
        await pilot.press("f9")
        await _wait(pilot)
        assert _pane(app).split
        assert "Hola" in _rendered(_preview(app))


async def test_long_markdown_refreshes_fast(tmp_path: Path):
    """A long split preview opens, and refreshes after the pause, in well under 1 s."""
    text = "# Title\n\n" + "".join(f"- item {i} with `code` and **bold**\n" for i in range(1000))
    app = VgNotebookApp(start_path=_write(tmp_path, "long.md", text))
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(pilot, 3)
        start = time.perf_counter()
        await pilot.press("alt+p")
        await pilot.pause()
        preview = _preview(app)
        while "Title" not in preview.rendered_text():
            await pilot.pause(0.01)
            assert time.perf_counter() - start < 5
        assert time.perf_counter() - start < 1
        await pilot.press("end", "Z")
        start = time.perf_counter()
        while "TitleZ" not in preview.rendered_text():
            await pilot.pause(0.01)
            assert time.perf_counter() - start < 5
        assert time.perf_counter() - start < SPLIT_REFRESH_SECONDS + 1
