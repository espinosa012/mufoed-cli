"""File I/O operations management."""

from __future__ import annotations

import errno
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import send2trash

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

from vg_notebook.documents import EditableDocument
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.managers.atomic_write import atomic_write_text

PDF_READER_MODULE = "vg_notebook.managers.pdf_reader"
"""Module run as a separate process to extract a PDF's text."""


def extract_pdf_text_in_process(file_path: Path) -> str:
    """:meth:`FileManager.extract_pdf_text` run in a separate Python process.

    ``pdfplumber`` is pure Python: in a thread it holds the GIL and stalls the UI. The
    child is ``python -I -m vg_notebook.managers.pdf_reader <path>`` with its own pipes
    (``-I``: a stray module in the working directory is never imported).

    Raises:
        RuntimeError: The PDF cannot be read, or the reader process failed
    """
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-m", PDF_READER_MODULE, str(file_path)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise RuntimeError(f"Cannot open PDF '{file_path.name}': {error}") from error
    try:
        payload = json.loads(result.stdout)
    except ValueError:
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("text"), str):
        return payload["text"]
    if isinstance(payload, dict) and isinstance(payload.get("error"), str):
        raise RuntimeError(payload["error"])
    detail = result.stderr.decode(errors="replace").strip().splitlines()
    reason = detail[-1] if detail else f"exit code {result.returncode}"
    raise RuntimeError(f"Cannot open PDF '{file_path.name}': the PDF reader failed ({reason}).")


PROJECT_FILES_LIMIT = 20_000
"""Most files listed by quick open."""
SKIPPED_DIRS = frozenset({"__pycache__", "node_modules"})
"""Folders quick open never enters (besides hidden ones)."""


class FileManager:
    """Manages file reading, writing, and format conversion."""

    @staticmethod
    def disk_signature(path: Path) -> tuple[int, int] | None:
        """``(mtime_ns, size)`` of ``path``, or None if it does not exist or cannot be read."""
        try:
            stat = path.stat()
        except OSError:
            return None
        return stat.st_mtime_ns, stat.st_size

    @staticmethod
    def file_size(path: Path) -> int | None:
        """Size of ``path`` in bytes, or None if it cannot be read."""
        try:
            return path.stat().st_size
        except OSError:
            return None

    @staticmethod
    def create_file(path: Path) -> None:
        """Create an empty file, with any missing parent folders.

        Raises:
            FileExistsError: If ``path`` already exists
            OSError: If it cannot be created
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=False)

    @staticmethod
    def create_folder(path: Path) -> None:
        """Create a folder, with any missing parent folders.

        Raises:
            FileExistsError: If ``path`` already exists
            OSError: If it cannot be created
        """
        path.mkdir(parents=True, exist_ok=False)

    @staticmethod
    def move(source: Path, target: Path) -> None:
        """Rename or move ``source`` to ``target`` (creating ``target``'s parent folders).

        Raises:
            FileExistsError: If ``target`` already exists
            OSError: If it cannot be moved
        """
        if target.exists() or target.is_symlink():
            raise FileExistsError(errno.EEXIST, "already exists", str(target))
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            source.rename(target)
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
            shutil.move(str(source), str(target))

    @staticmethod
    def list_project_files(
        root: Path, *, limit: int = PROJECT_FILES_LIMIT, include_dirs: bool = False
    ) -> list[Path]:
        """Files under ``root`` for quick open, sorted by relative path (case-insensitive).

        Hidden folders, ``__pycache__`` and ``node_modules`` are skipped (hidden files are
        kept, e.g. ``.env``); folder symlinks are not followed; at most ``limit`` entries.
        With ``include_dirs`` the (non-pruned) folders are listed too, except ``root``.
        """
        found: list[Path] = []
        for directory, folders, files in os.walk(root, followlinks=False):
            folders[:] = sorted(
                name for name in folders if not name.startswith(".") and name not in SKIPPED_DIRS
            )
            names = [*folders, *files] if include_dirs else files
            for name in names:
                found.append(Path(directory) / name)
                if len(found) >= limit:
                    break
            if len(found) >= limit:
                break
        return sorted(found, key=lambda path: str(path.relative_to(root)).lower())

    @staticmethod
    def read_text_file(file_path: Path) -> str:
        """Read a text file from disk.

        Args:
            file_path: Path to the file

        Returns:
            File contents as string

        Raises:
            OSError: If file cannot be read
            UnicodeDecodeError: If file is not valid UTF-8
        """
        return file_path.read_text(encoding="utf-8")

    @staticmethod
    def write_text_file(file_path: Path, content: str) -> None:
        """Write text content to a file.

        Args:
            file_path: Path to the file
            content: Text content to write

        Raises:
            OSError: If file cannot be written
        """
        atomic_write_text(file_path, content)

    @staticmethod
    def extract_pdf_text(file_path: Path) -> str:
        """Extract text from a PDF file.

        Args:
            file_path: Path to the PDF file

        Returns:
            Extracted text with page markers

        Raises:
            RuntimeError: If PDF cannot be opened or is encrypted
        """
        if pdfplumber is None:
            raise RuntimeError("Cannot open PDF: dependency 'pdfplumber' is not installed.")

        try:
            with pdfplumber.open(file_path) as pdf:
                if FileManager._is_pdf_encrypted(pdf):
                    raise RuntimeError(
                        f"Cannot open PDF '{file_path.name}': "
                        "file is encrypted or password protected."
                    )

                sections = []
                for index, page in enumerate(pdf.pages, start=1):
                    page_text = page.extract_text(layout=True) or ""
                    sections.append(f"--- Page {index} ---\n{page_text}")
                return "\n\n".join(sections)
        except RuntimeError:
            raise
        except Exception as error:
            raise RuntimeError(f"Cannot open PDF '{file_path.name}': {error}") from error

    @staticmethod
    def extract_pdf_text_isolated(file_path: Path) -> str:
        """:meth:`extract_pdf_text` in a separate process (see ``extract_pdf_text_in_process``)."""
        return extract_pdf_text_in_process(file_path)

    @staticmethod
    def _is_pdf_encrypted(pdf) -> bool:
        """Check if a PDF is encrypted.

        Args:
            pdf: pdfplumber PDF object

        Returns:
            True if encrypted, False otherwise
        """
        if bool(getattr(pdf, "is_encrypted", False)):
            return True
        doc = getattr(pdf, "doc", None)
        if doc is None:
            return False
        return bool(getattr(doc, "is_encrypted", False))

    @staticmethod
    def read_csv(file_path: Path, default_delimiter: str) -> CsvDocument:
        """Read a CSV/TSV file without translating line endings.

        The delimiter is detected from the content (``.tsv`` is always a tab);
        ``default_delimiter`` is used when detection is inconclusive.

        Raises:
            OSError: If file cannot be read
            UnicodeDecodeError: If file is not valid UTF-8
        """
        with file_path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        return CsvDocument.from_text(
            text, default_delimiter=default_delimiter, suffix=file_path.suffix
        )

    @staticmethod
    def trash(path: Path) -> None:
        """Move a file, directory or symbolic link (the link itself) to the system trash.

        Raises:
            OSError: If the trash is not available or the move fails.
        """
        send2trash.send2trash(path)

    @staticmethod
    def delete_permanently(path: Path) -> None:
        """Delete without trash. Symbolic links are removed, never their target.

        Raises:
            OSError: If the path cannot be deleted.
        """
        if path.is_symlink() or not path.is_dir():
            path.unlink()
        else:
            shutil.rmtree(path)

    @staticmethod
    def save_document(document: EditableDocument, file_path: Path) -> None:
        """Write an editor's content to ``file_path`` atomically and mark it saved.

        Raises:
            OSError: If the file cannot be written (the document stays unsaved).
        """
        atomic_write_text(file_path, document.text_to_save(), newline=document.write_newline)
        document.saved_as(file_path)
