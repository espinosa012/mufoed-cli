"""File I/O operations management."""

from __future__ import annotations

import shutil
from pathlib import Path

import send2trash

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_document import CsvDocument
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers.atomic_write import atomic_write_text


class FileManager:
    """Manages file reading, writing, and format conversion."""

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
    def save_editor(editor: EditorTextArea, file_path: Path) -> None:
        """Save an editor's content to disk.

        Args:
            editor: The editor to save
            file_path: Path to save to

        Raises:
            OSError: If file cannot be written
        """
        # Preserve cursor position
        cursor_pos = editor.cursor_location

        FileManager.write_text_file(file_path, editor.text)
        editor.file_path = file_path
        editor.set_language_for_path(file_path)
        editor.mark_saved()

        # Restore cursor position
        editor.cursor_location = cursor_pos

    @staticmethod
    def save_csv_editor(editor: CsvEditor, file_path: Path) -> None:
        """Save a CsvEditor's content to disk.

        Args:
            editor: The CsvEditor to save
            file_path: Path to save to

        Raises:
            OSError: If file cannot be written
        """
        # newline="" keeps the document's own line endings byte for byte.
        atomic_write_text(file_path, editor.to_csv_text(), newline="")
        editor.file_path = file_path
        editor.mark_saved()
