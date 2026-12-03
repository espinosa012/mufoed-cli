"""markdown-preview: Ctrl+, toggles a Markdown tab between text and rendered preview."""

from __future__ import annotations

import time
from pathlib import Path

from textual.widgets import Static

from conftest import settle
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.ui.modals import GotoLineModal
from vg_notebook.ui.status import preview_status
from vg_notebook.ui.widgets import EditorTabPane, FindBar, MarkdownPreview


def _status(app: VgNotebookApp) -> str:
    return str(app.query_one("#status-bar", Static).render())


def _pane(app: VgNotebookApp) -> EditorTabPane:
    pane = app.tab_manager.get_current_tab_pane()
    assert pane is not None
    return pane


def _editor(app: VgNotebookApp) -> EditorTextArea:
    content = app.tab_manager.get_current_content()
    assert isinstance(content, EditorTextArea)
    return content


async def _open(tmp_path: Path, name: str, text: str) -> VgNotebookApp:
    path = tmp_path / name
    path.write_text(text)
    return VgNotebookApp(start_path=path)


async def _wait(pilot, times: int = 6) -> None:
    for _ in range(times):
        await pilot.pause(0.02)


def test_preview_status():
    assert preview_status("Markdown") == "Preview | Markdown"


async def test_toggle_renders_unsaved_text_and_back(tmp_path: Path):
    app = await _open(tmp_path, "notas.md", "")
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(pilot, 3)
        editor = _editor(app)
        await pilot.press(*"# Hola", "enter", *"texto")
        await settle(pilot)
        cursor = editor.cursor_location
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        pane = _pane(app)
        assert pane.previewing
        viewer = pane.preview
        assert isinstance(viewer, MarkdownPreview)
        assert viewer.display and not editor.display
        assert app.focused is not None and viewer in app.focused.ancestors_with_self
        assert viewer.text == editor.text == "# Hola\ntexto"
        rendered = viewer.rendered_text()
        assert "Hola" in rendered and "#" not in rendered, rendered
        assert editor.dirty
        assert _status(app) == "Preview | Markdown"
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        assert not pane.previewing
        assert not viewer.is_attached
        assert editor.display
        assert app.focused is editor
        assert editor.cursor_location == cursor
        assert _status(app).startswith("Ln 2, Col 6 | Markdown")


async def test_plain_text_does_nothing(tmp_path: Path):
    app = await _open(tmp_path, "notas.txt", "# no\n")
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        assert not _pane(app).previewing
        assert _editor(app).display


async def test_each_tab_keeps_its_mode(tmp_path: Path):
    app = await _open(tmp_path, "a.md", "# A\n")
    (tmp_path / "b.md").write_text("# B\n")
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        app._open_file_in_tab(tmp_path / "b.md")
        await _wait(pilot)
        assert not _pane(app).previewing
        await pilot.press("ctrl+pageup")
        await _wait(pilot)
        pane = _pane(app)
        assert pane.previewing
        assert _status(app) == "Preview | Markdown"
        assert app.focused is not None and pane.preview in app.focused.ancestors_with_self


async def test_save_from_the_preview(tmp_path: Path):
    app = await _open(tmp_path, "a.md", "")
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press(*"hola", "ctrl+comma")
        await _wait(pilot)
        await pilot.press("ctrl+s")
        await _wait(pilot)
        assert (tmp_path / "a.md").read_text() == "hola"
        assert not _editor(app).dirty


async def test_search_and_go_to_line_warn(tmp_path: Path, monkeypatch):
    app = await _open(tmp_path, "a.md", "uno\n")
    notes: list[str] = []
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        await pilot.press("ctrl+f")
        await _wait(pilot)
        await pilot.press("ctrl+r")
        await _wait(pilot)
        await pilot.press("ctrl+g")
        await _wait(pilot)
        assert not app.query_one("#find-bar", FindBar).is_open
        assert not isinstance(app.screen, GotoLineModal)
        assert notes == [
            "Switch to the text view (Ctrl+T) to search",
            "Switch to the text view (Ctrl+T) to search",
            "Switch to the text view (Ctrl+T) to go to a line",
        ]


async def test_links_do_not_open(tmp_path: Path, monkeypatch):
    app = await _open(tmp_path, "a.md", "[x](https://example.com)\n")
    opened: list[str] = []
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        monkeypatch.setattr(app, "open_url", lambda url, **_kw: opened.append(url))
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        viewer = _pane(app).preview
        assert viewer is not None
        lines = viewer.rendered_text().splitlines()
        row = next(i for i, line in enumerate(lines) if "x (https://example.com)" in line)
        for word in ("x", "example"):
            await pilot.click(viewer.document, offset=(lines[row].index(word), row))
        await _wait(pilot)
        assert opened == []


async def test_close_tab_from_the_preview(tmp_path: Path):
    app = await _open(tmp_path, "a.md", "# A\n")
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        await pilot.press("ctrl+comma")
        await _wait(pilot)
        await pilot.press("ctrl+w")
        await _wait(pilot)
        assert app.tab_manager.get_current_content() is None


LONG_MARKDOWN = "# Title\n\n" + "".join(
    f"- item {i} with `code` and **bold**\n" for i in range(1000)
)


async def test_long_markdown_opens_fast(tmp_path: Path):
    """Hundreds of blocks: the preview is one widget, so it opens in well under 1 s."""
    app = await _open(tmp_path, "long.md", LONG_MARKDOWN)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(pilot, 3)
        start = time.perf_counter()
        await pilot.press("ctrl+t")
        await pilot.pause()
        viewer = _pane(app).preview
        assert viewer is not None
        while "Title" not in viewer.rendered_text():
            await pilot.pause(0.01)
            assert time.perf_counter() - start < 5
        elapsed = time.perf_counter() - start
        assert elapsed < 1, elapsed
        assert len(list(viewer.walk_children())) == 1
        assert "item 999" in viewer.rendered_text()
