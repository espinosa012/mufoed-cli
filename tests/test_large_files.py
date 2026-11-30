"""Large files ask first; PDFs are read in a thread (openspec change large-file-opening)."""

from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest

from conftest import settle, wait_workers
from vg_notebook.app import VgNotebookApp
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers import pdf_reader
from vg_notebook.managers.config_manager import ConfigManager
from vg_notebook.managers.file_manager import FileManager, extract_pdf_text_in_process
from vg_notebook.ui.modals import ConfirmModal, InfoModal

SMALL_LIMIT = 1024
"""``LARGE_FILE_BYTES`` in most tests, so "large" files stay quick to open."""


@pytest.fixture
def small_limit(monkeypatch):
    monkeypatch.setattr("vg_notebook.app.LARGE_FILE_BYTES", SMALL_LIMIT)


def _write(path: Path, size: int, line: str = "una línea de notas\n") -> Path:
    data = (line * (size // len(line.encode()) + 1)).encode()[:size]
    path.write_bytes(data)
    return path


def _notes(app: VgNotebookApp, monkeypatch) -> list[str]:
    notes: list[str] = []
    monkeypatch.setattr(app, "notify", lambda message, **_kw: notes.append(str(message)))
    return notes


def _open_names(app: VgNotebookApp) -> list[str]:
    names = []
    for content in [*app.query(EditorTextArea), *app.query(CsvEditor)]:
        if content.file_path is not None and not isinstance(content.parent, CsvEditor):
            names.append(content.file_path.name)
    return sorted(names)


# --- Large files ----------------------------------------------------------------


def test_file_size(tmp_path):
    assert FileManager.file_size(_write(tmp_path / "a.md", 10)) == 10
    assert FileManager.file_size(tmp_path / "missing.md") is None


async def test_large_file_question_text(tmp_path):
    big = _write(tmp_path / "big.md", 5 * 1024 * 1024)
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(big)
        await settle(pilot)
        screen = app.screen
        assert isinstance(screen, ConfirmModal)
        assert screen.message == "big.md is 5.0 MB and may take a few seconds to open. Open it?"
        await pilot.click("#confirm-no")
        await settle(pilot)
        assert _open_names(app) == []


async def test_confirming_opens_the_file(tmp_path, small_limit):
    big = _write(tmp_path / "big.md", 4 * SMALL_LIMIT)
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(big)
        await settle(pilot)
        assert isinstance(app.screen, ConfirmModal)
        await pilot.click("#confirm-yes")
        await settle(pilot, 3)
        assert not isinstance(app.screen, ConfirmModal)
        assert _open_names(app) == ["big.md"]


@pytest.mark.parametrize("answer", ["no", "escape"])
async def test_cancelling_opens_nothing(tmp_path, small_limit, answer):
    big = _write(tmp_path / "big.csv", 3 * SMALL_LIMIT, "a,b,c\n")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(big)
        await settle(pilot)
        assert isinstance(app.screen, ConfirmModal)
        if answer == "no":
            await pilot.click("#confirm-no")
        else:
            await pilot.press("escape")
        await settle(pilot)
        assert not isinstance(app.screen, ConfirmModal)
        assert _open_names(app) == []
        # The question can be asked again
        app._open_file_in_tab(big)
        await settle(pilot)
        assert isinstance(app.screen, ConfirmModal)


async def test_large_csv_asks_and_opens(tmp_path, small_limit):
    big = _write(tmp_path / "big.csv", 3 * SMALL_LIMIT, "a,b,c\n")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(big)
        await settle(pilot)
        assert isinstance(app.screen, ConfirmModal)
        await pilot.click("#confirm-yes")
        await settle(pilot, 3)
        assert isinstance(app.tab_manager.get_current_content(), CsvEditor)


async def test_small_file_opens_without_asking(tmp_path, small_limit):
    notes = _write(tmp_path / "notas.md", SMALL_LIMIT // 2)
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(notes)
        await settle(pilot, 3)
        assert not isinstance(app.screen, ConfirmModal)
        assert _open_names(app) == ["notas.md"]


async def test_asking_twice_shows_one_question(tmp_path, small_limit):
    big = _write(tmp_path / "big.md", 4 * SMALL_LIMIT)
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(big)
        app._open_file_in_tab(big)
        await settle(pilot)
        assert sum(isinstance(screen, ConfirmModal) for screen in app.screen_stack) == 1
        await pilot.click("#confirm-yes")
        await settle(pilot, 3)
        assert _open_names(app) == ["big.md"]
        assert len(app.screen_stack) == 1


async def test_session_restore_does_not_ask(tmp_path, small_limit):
    big = _write(tmp_path / "big.md", 4 * SMALL_LIMIT)
    ConfigManager().set_session(tmp_path.resolve(), [{"path": str(big), "cursor": None}], 0)
    app = VgNotebookApp()
    async with app.run_test() as pilot:
        await settle(pilot, 5)
        assert not isinstance(app.screen, ConfirmModal)
        assert _open_names(app) == ["big.md"]


async def test_reload_after_a_disk_change_does_not_ask(tmp_path, small_limit):
    path = _write(tmp_path / "notas.md", SMALL_LIMIT // 2)
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(path)
        await settle(pilot, 3)
        _write(path, 4 * SMALL_LIMIT, "otra línea más larga\n")
        app.check_disk_changes()
        await settle(pilot, 3)
        assert not isinstance(app.screen, ConfirmModal)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        assert editor.text.startswith("otra línea más larga")


# --- PDFs in a thread -------------------------------------------------------------


class _BlockedExtraction:
    """``extract_pdf_text`` replacement that waits until ``release()``."""

    def __init__(self, result: str | Exception = "--- Page 1 ---\nhola") -> None:
        self.calls = 0
        self.result = result
        self._go = threading.Event()

    def __call__(self, path: Path) -> str:
        self.calls += 1
        assert self._go.wait(5), "extraction never released"
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    def release(self) -> None:
        self._go.set()


@pytest.fixture
def extraction(monkeypatch):
    def install(result: str | Exception = "--- Page 1 ---\nhola") -> _BlockedExtraction:
        fake = _BlockedExtraction(result)
        monkeypatch.setattr(
            "vg_notebook.managers.file_manager.FileManager.extract_pdf_text", staticmethod(fake)
        )
        return fake

    return install


async def test_ui_responds_while_a_pdf_is_read(tmp_path, monkeypatch, extraction):
    fake = extraction()
    notes_file = _write(tmp_path / "notas.md", 10, "x")
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    app = VgNotebookApp(start_path=notes_file)
    async with app.run_test() as pilot:
        await settle(pilot, 3)
        notes = _notes(app, monkeypatch)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        editor.focus()
        app._open_file_in_tab(pdf)
        await settle(pilot)
        assert notes == ["Reading doc.pdf…"]
        await pilot.press("end", *"abc")
        await settle(pilot)
        # Typed while the extraction is still blocked
        assert editor.text.rstrip("\n").endswith("abc")
        assert _open_names(app) == ["notas.md"]
        fake.release()
        await wait_workers(pilot, "pdf")
        await settle(pilot, 3)
        assert _open_names(app) == ["doc.pdf", "notas.md"]
        pdf_editor = app.tab_manager.get_current_content()
        assert isinstance(pdf_editor, EditorTextArea)
        assert pdf_editor.file_path == pdf.resolve()
        assert pdf_editor.read_only
        assert pdf_editor.text == "--- Page 1 ---\nhola"


async def test_pdf_asked_twice_is_read_once(tmp_path, extraction):
    fake = extraction()
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(pdf)
        app._open_file_in_tab(pdf)
        await settle(pilot)
        fake.release()
        await wait_workers(pilot, "pdf")
        await settle(pilot, 3)
        assert fake.calls == 1
        assert _open_names(app) == ["doc.pdf"]
        # Once open, asking again focuses the tab without reading it again
        app._open_file_in_tab(pdf)
        await settle(pilot)
        assert fake.calls == 1


async def test_encrypted_pdf_shows_a_dialog(tmp_path, extraction):
    fake = extraction(RuntimeError("doc.pdf is encrypted"))
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(pdf)
        fake.release()
        await wait_workers(pilot, "pdf")
        await settle(pilot, 3)
        assert isinstance(app.screen, InfoModal)
        assert _open_names(app) == []


async def test_unreadable_pdf_notifies(tmp_path, monkeypatch, extraction):
    fake = extraction(OSError("disk error"))
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        notes = _notes(app, monkeypatch)
        app._open_file_in_tab(pdf)
        fake.release()
        await wait_workers(pilot, "pdf")
        await settle(pilot, 3)
        assert any(note.startswith("Cannot read") for note in notes)
        assert _open_names(app) == []


# --- The real PDF reader process ---------------------------------------------------


def _make_pdf(path: Path, pages: list[str]) -> Path:
    """A minimal valid PDF with one line of Helvetica text per page."""
    count = len(pages)
    font = 3 + 2 * count
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{3 + 2 * i} 0 R' for i in range(count))}] "
        f"/Count {count} >>",
    ]
    for i, text in enumerate(pages):
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET\n"
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {4 + 2 * i} 0 R "
            f"/Resources << /Font << /F1 {font} 0 R >> >> >>"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}endstream")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out.encode("latin-1")))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(out.encode("latin-1"))
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    path.write_bytes(out.encode("latin-1"))
    return path


def test_reader_process_extracts_like_in_process(tmp_path):
    pdf = _make_pdf(tmp_path / "doc.pdf", ["Hola primera", "Adios segunda"])
    text = extract_pdf_text_in_process(pdf)
    assert text == FileManager.extract_pdf_text(pdf)
    assert "--- Page 1 ---" in text and "--- Page 2 ---" in text
    assert "Hola primera" in text and "Adios segunda" in text


def test_reader_process_reports_errors(tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(RuntimeError, match="Cannot open PDF 'bad.pdf'"):
        extract_pdf_text_in_process(bad)


async def test_app_reads_a_real_pdf_in_a_process(tmp_path, monkeypatch):
    monkeypatch.setattr(
        FileManager, "extract_pdf_text_isolated", staticmethod(extract_pdf_text_in_process)
    )
    pdf = _make_pdf(tmp_path / "doc.pdf", ["Hola desde otro proceso"])
    app = VgNotebookApp(start_path=tmp_path)
    async with app.run_test() as pilot:
        await settle(pilot)
        app._open_file_in_tab(pdf)
        await wait_workers(pilot, "pdf", timeout=30)
        await settle(pilot, 3)
        editor = app.tab_manager.get_current_content()
        assert isinstance(editor, EditorTextArea)
        assert editor.read_only
        assert "Hola desde otro proceso" in editor.text


def test_reader_module_prints_json(tmp_path, capsys):
    pdf = _make_pdf(tmp_path / "doc.pdf", ["Uno"])
    assert pdf_reader.main(["pdf_reader", str(pdf)]) == 0
    assert "Uno" in json.loads(capsys.readouterr().out)["text"]
    assert pdf_reader.main(["pdf_reader", str(tmp_path / "missing.pdf")]) == 0
    assert json.loads(capsys.readouterr().out)["error"].startswith("Cannot open PDF")
    assert pdf_reader.main(["pdf_reader"]) == 2


def test_reader_process_failure_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr("vg_notebook.managers.file_manager.PDF_READER_MODULE", "no_such_module")
    with pytest.raises(RuntimeError, match="the PDF reader failed"):
        extract_pdf_text_in_process(tmp_path / "doc.pdf")
