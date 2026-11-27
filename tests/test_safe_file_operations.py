"""Scenario tests for openspec change safe-file-operations.

Each test names the spec requirement / scenario it covers
(openspec/changes/safe-file-operations/specs/...). The system trash is never
touched: tests replace ``FileManager.trash``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from textual.widgets import TabbedContent

from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.managers import atomic_write as aw
from vg_notebook.managers.config_manager import ConfigManager

# ------------------------------------------------------------------ helpers


def _tab_labels(app: VgNotebookApp) -> list[str]:
    tabs = app.query_one("#main-tabs", TabbedContent)
    return [str(tab.label) for tab in tabs.query("ContentTab")]


async def _settle(pilot, times: int = 2) -> None:
    for _ in range(times):
        await pilot.pause()


def _capture_notifications(app: VgNotebookApp, monkeypatch) -> list[str]:
    messages: list[str] = []
    original = app.notify

    def notify(message, *args, **kwargs):
        messages.append(str(message))
        return original(message, *args, **kwargs)

    monkeypatch.setattr(app, "notify", notify)
    return messages


@pytest.fixture
def root(tmp_path: Path) -> Path:
    folder = tmp_path / "root"
    folder.mkdir()
    return folder


# ------------------------------------------------------- escritura atómica


class TestEscrituraAtomica:
    async def test_failure_while_saving_keeps_file_and_dirty_marker(self, root: Path, monkeypatch):
        target = root / "a.md"
        target.write_text("original\n", encoding="utf-8")
        app = VgNotebookApp(start_path=target)
        async with app.run_test() as pilot:
            await _settle(pilot)
            messages = _capture_notifications(app, monkeypatch)
            await pilot.press("x")
            await pilot.pause()

            def fail_fsync(fd):
                raise OSError("disk full")

            monkeypatch.setattr(aw.os, "fsync", fail_fsync)
            await pilot.press("ctrl+s")
            await _settle(pilot)
            assert target.read_text(encoding="utf-8") == "original\n"
            assert any(m.startswith("Save failed") for m in messages)
            assert _tab_labels(app) == ["a.md*"]

    def test_config_save_failure_keeps_previous_file(self, tmp_path: Path, monkeypatch):
        config_path = tmp_path / "config.json"
        manager = ConfigManager(config_path)
        manager.sidebar_width = 30
        before = config_path.read_bytes()

        def fail_replace(src, dst):
            raise OSError("cannot replace")

        monkeypatch.setattr(aw.os, "replace", fail_replace)
        manager.sidebar_width = 40  # must not raise

        assert config_path.read_bytes() == before
        assert json.loads(before)["sidebar_width"] == 30
        assert manager.sidebar_width == 40  # in-memory value is kept

    async def test_save_through_symlink_keeps_link(self, root: Path):
        real_dir = root / "real"
        real_dir.mkdir()
        real = real_dir / "nota.md"
        real.write_text("antes\n", encoding="utf-8")
        link = root / "nota.md"
        link.symlink_to(real)
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(link)
            await _settle(pilot)
            editor = app.query_one(EditorTextArea)
            editor.insert("x")
            await pilot.press("ctrl+s")
            await _settle(pilot)
        assert link.is_symlink()
        assert real.read_text(encoding="utf-8").startswith("x")


# ------------------------------------------------- registro de ficheros abiertos


async def _save_untitled_as(app: VgNotebookApp, pilot, name: str, text: str = "nuevo") -> None:
    """Create an untitled tab with ``text`` and answer the filename prompt with ``name``."""
    from vg_notebook.ui.modals import FilenamePromptModal

    app.action_new_file()
    await _settle(pilot)
    editor = app.tab_manager.get_current_content()
    assert isinstance(editor, EditorTextArea)
    editor.insert(text)
    app.action_save_file()
    await _settle(pilot)
    modal = app.query_one(FilenamePromptModal)
    modal._callback(name)
    modal.remove()
    await _settle(pilot)


class TestRegistro:
    async def test_rapid_double_open_creates_one_tab(self, root: Path):
        target = root / "a.md"
        target.write_text("a\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            app._open_file_in_tab(target)  # before the first tab is mounted
            await _settle(pilot, 3)
            assert _tab_labels(app) == ["a.md"]

    async def test_reopen_after_save_as_activates_same_tab(self, root: Path):
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _save_untitled_as(app, pilot, "ideas")
            assert (root / "ideas.md").exists()
            assert _tab_labels(app) == ["ideas.md"]
            app._open_file_in_tab(root / "ideas.md")
            await _settle(pilot)
            assert _tab_labels(app) == ["ideas.md"]


class TestOpenPathsUnder:
    def _manager(self, paths: list[Path]):
        from vg_notebook.managers.tab_manager import TabManager

        manager = TabManager(app=None)  # type: ignore[arg-type]
        manager._open_files = {path: f"tab-{i}" for i, path in enumerate(paths)}
        return manager

    def test_file_directory_subdirectory_and_prefix(self, tmp_path: Path):
        docs = tmp_path / "docs"
        (docs / "sub").mkdir(parents=True)
        (tmp_path / "docs2").mkdir()
        a, b, c = docs / "a.md", docs / "sub" / "b.md", tmp_path / "docs2" / "c.md"
        manager = self._manager([a, b, c])
        assert manager.open_paths_under(a) == [a]
        assert sorted(manager.open_paths_under(docs)) == sorted([a, b])
        assert manager.open_paths_under(docs / "sub") == [b]
        assert manager.open_paths_under(tmp_path / "docs2") == [c]  # not docs/*

    def test_symlink_only_covers_the_link(self, tmp_path: Path):
        real = tmp_path / "proyecto"
        real.mkdir()
        inner = real / "x.md"
        inner.write_text("x", encoding="utf-8")
        link = tmp_path / "atajo"
        link.symlink_to(real)
        manager = self._manager([inner.resolve()])
        assert manager.open_paths_under(link) == []
        assert manager.open_paths_under(real) == [inner.resolve()]


# --------------------------------------------------------------- guardar como


class TestConfirmModal:
    @pytest.mark.parametrize(("action", "expected"), [("yes", True), ("no", False), ("esc", False)])
    async def test_answers(self, action: str, expected: bool):
        from textual.app import App

        from vg_notebook.ui.modals import ConfirmModal

        answers: list[bool] = []
        app = App()
        async with app.run_test() as pilot:
            app.push_screen(ConfirmModal("Sure?", answers.append))
            await _settle(pilot)
            if action == "esc":
                await pilot.press("escape")
            else:
                await pilot.click(f"#confirm-{action}")
            await _settle(pilot)
            assert answers == [expected]
            assert not isinstance(app.screen, ConfirmModal)


class TestGuardarComo:
    async def test_confirm_overwrite(self, root: Path):
        from vg_notebook.ui.modals import ConfirmModal

        (root / "ideas.md").write_text("viejo\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _save_untitled_as(app, pilot, "ideas", text="nuevo")
            assert isinstance(app.screen, ConfirmModal)
            await pilot.click("#confirm-yes")
            await _settle(pilot)
            assert (root / "ideas.md").read_text(encoding="utf-8") == "nuevo"
            assert _tab_labels(app) == ["ideas.md"]

    async def test_reject_overwrite(self, root: Path):
        from vg_notebook.ui.modals import ConfirmModal

        (root / "ideas.md").write_text("viejo\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await _save_untitled_as(app, pilot, "ideas", text="nuevo")
            assert isinstance(app.screen, ConfirmModal)
            await pilot.click("#confirm-no")
            await _settle(pilot)
            assert (root / "ideas.md").read_text(encoding="utf-8") == "viejo\n"
            assert _tab_labels(app) == ["untitled-1"]
            editor = app.tab_manager.get_current_content()
            assert editor.file_path is None and editor.dirty

    async def test_reject_overwrite_in_close_flow_keeps_tab(self, root: Path):
        from vg_notebook.ui.modals import ConfirmModal, FilenamePromptModal, SaveDiscardCancelModal

        (root / "ideas.md").write_text("viejo\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await _settle(pilot)
            app.tab_manager.get_current_content().insert("nuevo")
            await pilot.pause()
            app.action_close_tab()
            await _settle(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.click("#save")
            await _settle(pilot)
            prompt = app.query_one(FilenamePromptModal)
            prompt._callback("ideas")
            prompt.remove()
            await _settle(pilot)
            assert isinstance(app.screen, ConfirmModal)
            await pilot.click("#confirm-no")
            await _settle(pilot)
            assert _tab_labels(app) == ["untitled-1"]
            assert (root / "ideas.md").read_text(encoding="utf-8") == "viejo\n"

    async def test_destination_open_in_another_tab(self, root: Path, monkeypatch):
        target = root / "ideas.md"
        target.write_text("abierto\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            await _settle(pilot)
            messages = _capture_notifications(app, monkeypatch)
            await _save_untitled_as(app, pilot, "ideas", text="nuevo")
            assert any("already open in another tab" in m for m in messages)
            assert target.read_text(encoding="utf-8") == "abierto\n"
            assert _tab_labels(app) == ["ideas.md", "untitled-1"]


class TestOrdenDeLosDialogos:
    """Dialogs close before running their callback (found while testing D5)."""

    async def test_close_untitled_with_changes_shows_filename_prompt(self, root: Path):
        from vg_notebook.ui.modals import FilenamePromptModal, SaveDiscardCancelModal

        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.action_new_file()
            await _settle(pilot)
            app.tab_manager.get_current_content().insert("texto")
            await pilot.pause()
            app.action_close_tab()
            await _settle(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.click("#save")
            await _settle(pilot)
            assert not isinstance(app.screen, SaveDiscardCancelModal)
            prompt = app.query_one(FilenamePromptModal)
            prompt._callback("guardado")
            prompt.remove()
            await _settle(pilot, 3)
            assert (root / "guardado.md").read_text(encoding="utf-8") == "texto"
            assert _tab_labels(app) == []

    async def test_quit_with_two_dirty_files_asks_for_each(self, root: Path):
        from vg_notebook.ui.modals import SaveDiscardCancelModal

        a, b = root / "a.md", root / "b.md"
        a.write_text("a\n", encoding="utf-8")
        b.write_text("b\n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            for path in (a, b):
                app._open_file_in_tab(path)
                await _settle(pilot)
                app.tab_manager.get_current_content().insert("x")
                await pilot.pause()
            app.action_quit()
            await _settle(pilot)
            assert isinstance(app.screen, SaveDiscardCancelModal)
            await pilot.click("#discard")
            await _settle(pilot, 3)
            assert isinstance(app.screen, SaveDiscardCancelModal)  # asks for the second file
            await pilot.click("#discard")
            await _settle(pilot, 3)
            assert not app.is_running
        assert a.read_text(encoding="utf-8") == "a\n" and b.read_text(encoding="utf-8") == "b\n"


# -------------------------------------------------------------------- borrado


@pytest.fixture
def fake_trash(monkeypatch):
    """Replace FileManager.trash; records paths and moves them to a fake trash dir."""
    from vg_notebook.managers.file_manager import FileManager

    calls: list[Path] = []
    state = {"fail": None}

    def trash(path: Path) -> None:
        if state["fail"] is not None:
            raise state["fail"]
        calls.append(path)
        FileManager.delete_permanently(path)

    monkeypatch.setattr(FileManager, "trash", staticmethod(trash))
    return calls, state


class TestFileManagerBorrado:
    def test_trash_delegates_to_send2trash(self, tmp_path: Path, monkeypatch):
        import send2trash

        from vg_notebook.managers.file_manager import FileManager

        seen: list = []
        monkeypatch.setattr(send2trash, "send2trash", seen.append)
        target = tmp_path / "x.md"
        FileManager.trash(target)
        assert seen == [target]

    def test_delete_permanently(self, tmp_path: Path):
        from vg_notebook.managers.file_manager import FileManager

        f = tmp_path / "f.md"
        f.write_text("x", encoding="utf-8")
        d = tmp_path / "d"
        (d / "sub").mkdir(parents=True)
        (d / "sub" / "g.md").write_text("g", encoding="utf-8")
        real = tmp_path / "proyecto"
        real.mkdir()
        (real / "keep.md").write_text("k", encoding="utf-8")
        link = tmp_path / "atajo"
        link.symlink_to(real)
        broken = tmp_path / "roto"
        broken.symlink_to(tmp_path / "no-existe")

        for path in (f, d, link, broken):
            FileManager.delete_permanently(path)

        assert not f.exists() and not d.exists()
        assert not link.is_symlink() and not broken.is_symlink()
        assert (real / "keep.md").read_text(encoding="utf-8") == "k"


class TestDeleteConfirmModal:
    async def test_shows_unsaved_names(self, tmp_path: Path):
        from textual.app import App
        from textual.widgets import Static

        from vg_notebook.ui.modals import DeleteConfirmModal

        app = App()
        async with app.run_test() as pilot:
            app.push_screen(DeleteConfirmModal(tmp_path / "docs", lambda _: None, ["a.md", "b.md"]))
            await _settle(pilot)
            text = str(app.screen.query_one("#delete-unsaved", Static).render())
            assert "Unsaved changes in: a.md, b.md" in text

    async def test_without_unsaved_names(self, tmp_path: Path):
        from textual.app import App

        from vg_notebook.ui.modals import DeleteConfirmModal

        app = App()
        async with app.run_test() as pilot:
            app.push_screen(DeleteConfirmModal(tmp_path / "x.md", lambda _: None))
            await _settle(pilot)
            assert not app.screen.query("#delete-unsaved")


class TestBorradoEnLaApp:
    async def _delete(self, app, pilot, path: Path, *, confirm: bool = True) -> None:
        app.prompt_delete(path)
        await _settle(pilot)
        await pilot.click("#confirm-delete" if confirm else "#cancel-delete")
        await _settle(pilot, 3)

    async def test_confirm_delete_file(self, root: Path, fake_trash, monkeypatch):
        calls, _ = fake_trash
        target = root / "viejo.md"
        target.write_text("x", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            messages = _capture_notifications(app, monkeypatch)
            await self._delete(app, pilot, target)
            assert calls == [target] and not target.exists()
            assert "Deleted viejo.md" in messages

    async def test_cancel_delete(self, root: Path, fake_trash):
        calls, _ = fake_trash
        target = root / "viejo.md"
        target.write_text("x", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app.prompt_delete(target)
            await _settle(pilot)
            await pilot.press("escape")
            await _settle(pilot)
            assert calls == [] and target.exists()

    async def test_cannot_delete_root(self, root: Path, fake_trash, monkeypatch):
        from vg_notebook.ui.modals import DeleteConfirmModal

        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            messages = _capture_notifications(app, monkeypatch)
            app.prompt_delete(root)
            await _settle(pilot)
            assert not isinstance(app.screen, DeleteConfirmModal)
            assert any("root directory" in m for m in messages)

    async def test_delete_directory(self, root: Path, fake_trash):
        calls, _ = fake_trash
        folder = root / "viejos"
        (folder / "sub").mkdir(parents=True)
        (folder / "sub" / "a.md").write_text("a", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await self._delete(app, pilot, folder)
            assert calls == [folder] and not folder.exists()

    async def test_no_trash_then_delete_permanently(self, root: Path, fake_trash):
        from vg_notebook.ui.modals import ConfirmModal

        calls, state = fake_trash
        state["fail"] = OSError("no trash on this volume")
        target = root / "datos.md"
        target.write_text("x", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await self._delete(app, pilot, target)
            assert isinstance(app.screen, ConfirmModal)
            assert "no trash on this volume" in app.screen.message
            await pilot.click("#confirm-yes")
            await _settle(pilot, 3)
            assert not target.exists()

    async def test_no_trash_and_reject_permanent_delete(self, root: Path, fake_trash):
        _, state = fake_trash
        state["fail"] = OSError("no trash")
        target = root / "datos.md"
        target.write_text("x", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            await _settle(pilot)
            await self._delete(app, pilot, target)
            await pilot.click("#confirm-no")
            await _settle(pilot, 3)
            assert target.exists()
            assert _tab_labels(app) == ["datos.md"]

    async def test_symlink_to_directory_keeps_target(self, root: Path, fake_trash):
        real = root / "proyecto"
        real.mkdir()
        (real / "keep.md").write_text("k", encoding="utf-8")
        link = root / "atajo"
        link.symlink_to(real)
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(link / "keep.md")
            await _settle(pilot)
            await self._delete(app, pilot, link)
            assert not link.is_symlink()
            assert (real / "keep.md").exists()
            assert _tab_labels(app) == ["keep.md"]  # its file still exists

    async def test_broken_symlink_can_be_deleted(self, root: Path, fake_trash):
        broken = root / "roto"
        broken.symlink_to(root / "no-existe")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            await self._delete(app, pilot, broken)
            assert not broken.is_symlink()

    async def test_delete_open_file_closes_tab(self, root: Path, fake_trash):
        target = root / "notas.md"
        target.write_text("n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            await _settle(pilot)
            await self._delete(app, pilot, target)
            assert _tab_labels(app) == []

    async def test_delete_directory_closes_only_its_tabs(self, root: Path, fake_trash):
        docs = root / "docs"
        (docs / "sub").mkdir(parents=True)
        a, b, other = docs / "a.md", docs / "sub" / "b.md", root / "otro.md"
        for path in (a, b, other):
            path.write_text(path.name, encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            for path in (a, b, other):
                app._open_file_in_tab(path)
                await _settle(pilot)
            await self._delete(app, pilot, docs)
            assert _tab_labels(app) == ["otro.md"]

    async def test_recreated_file_opens_in_new_tab(self, root: Path, fake_trash):
        target = root / "notas.md"
        target.write_text("viejo", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            await _settle(pilot)
            await self._delete(app, pilot, target)
            target.write_text("nuevo", encoding="utf-8")
            app._open_file_in_tab(target)
            await _settle(pilot)
            assert _tab_labels(app) == ["notas.md"]
            assert app.query_one(EditorTextArea).text == "nuevo"

    async def test_unsaved_changes_are_named_and_discarded(self, root: Path, fake_trash):
        from textual.widgets import Static

        from vg_notebook.ui.modals import DeleteConfirmModal, SaveDiscardCancelModal

        calls, _ = fake_trash
        target = root / "notas.md"
        target.write_text("n", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            app._open_file_in_tab(target)
            await _settle(pilot)
            app.query_one(EditorTextArea).insert("x")
            await pilot.pause()
            app.prompt_delete(target)
            await _settle(pilot)
            assert isinstance(app.screen, DeleteConfirmModal)
            text = str(app.screen.query_one("#delete-unsaved", Static).render())
            assert "notas.md" in text
            await pilot.click("#confirm-delete")
            await _settle(pilot, 3)
            assert calls == [target]
            assert not isinstance(app.screen, SaveDiscardCancelModal)
            assert _tab_labels(app) == []

    async def test_delete_key_on_sidebar_node_opens_confirmation(self, root: Path, fake_trash):
        from vg_notebook.ui.modals import DeleteConfirmModal
        from vg_notebook.ui.widgets import AsciiDirectoryTree

        (root / "solo.md").write_text("s", encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            sidebar = app.query_one("#sidebar", AsciiDirectoryTree)
            sidebar.focus()
            await _settle(pilot, 4)
            await pilot.press("down")
            await pilot.pause()
            await pilot.press("delete")
            await _settle(pilot)
            assert isinstance(app.screen, DeleteConfirmModal)
            assert app.screen.path.name == "solo.md"
            await pilot.press("escape")
            await _settle(pilot)
            assert (root / "solo.md").exists()

    async def test_delete_directory_with_active_tab_inside(self, root: Path, fake_trash):
        """Regression: closing several tabs at once, the active one among them."""
        docs = root / "docs"
        docs.mkdir()
        other, a, b = root / "otro.md", docs / "a.md", docs / "b.md"
        for path in (other, a, b):
            path.write_text(path.name, encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        async with app.run_test() as pilot:
            for path in (other, a, b):  # b.md ends up active
                app._open_file_in_tab(path)
                await _settle(pilot)
            await self._delete(app, pilot, docs)
            await _settle(pilot, 3)
            assert app.is_running
            assert _tab_labels(app) == ["otro.md"]


class TestSalirConVariosFicheros:
    """B3: each answer applies to the asked-about file, not to the active tab."""

    async def _quit_answering(self, root: Path, answer: str) -> tuple[list[str], VgNotebookApp]:
        from vg_notebook.ui.modals import SaveDiscardCancelModal

        paths = [root / name for name in ("a.md", "b.md", "c.md")]
        for path in paths:
            path.write_text(path.name, encoding="utf-8")
        app = VgNotebookApp(start_path=root)
        asked: list[str] = []
        async with app.run_test() as pilot:
            for path in paths:  # c.md ends up active
                app._open_file_in_tab(path)
                await _settle(pilot)
                app.tab_manager.get_current_content().insert("x")
                await pilot.pause()
            app.action_quit()
            await _settle(pilot)
            while isinstance(app.screen, SaveDiscardCancelModal) and len(asked) < 5:
                asked.append(app.screen.filename)
                await pilot.click(f"#{answer}")
                await _settle(pilot, 4)
        return asked, app

    async def test_discard_asks_for_every_file(self, root: Path):
        asked, app = await self._quit_answering(root, "discard")
        assert sorted(asked) == ["a.md", "b.md", "c.md"]
        assert not app.is_running
        assert [(root / n).read_text(encoding="utf-8") for n in ("a.md", "b.md", "c.md")] == [
            "a.md",
            "b.md",
            "c.md",
        ]

    async def test_save_saves_every_file(self, root: Path):
        asked, app = await self._quit_answering(root, "save")
        assert sorted(asked) == ["a.md", "b.md", "c.md"]
        assert not app.is_running
        assert [(root / n).read_text(encoding="utf-8") for n in ("a.md", "b.md", "c.md")] == [
            "xa.md",
            "xb.md",
            "xc.md",
        ]
