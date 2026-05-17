"""File I/O operations management."""

from __future__ import annotations
import csv
import io
from pathlib import Path

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    pdfplumber = None

from editor import CsvViewer, EditorTextArea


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
        file_path.write_text(content, encoding="utf-8")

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
                        f"Cannot open PDF '{file_path.name}': file is encrypted or password protected."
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
    def parse_csv(text: str, delimiter: str) -> list[list[str]]:
        """Parse CSV text into rows.
        
        Args:
            text: CSV content as string
            delimiter: CSV delimiter character
            
        Returns:
            List of rows, where each row is a list of cell values
        """
        reader = csv.reader(io.StringIO(text), delimiter=delimiter)
        rows = [list(row) for row in reader]
        if not rows:
            return [[""]]
        return rows

    @staticmethod
    def save_editor(editor: EditorTextArea, file_path: Path) -> None:
        """Save an editor's content to disk.
        
        Args:
            editor: The editor to save
            file_path: Path to save to
            
        Raises:
            OSError: If file cannot be written
        """
        FileManager.write_text_file(file_path, editor.text)
        editor.file_path = file_path
        editor.set_language_for_path(file_path)
        editor.mark_saved()

    @staticmethod
    def save_csv_viewer(viewer: CsvViewer, file_path: Path) -> None:
        """Save a CSV viewer's content to disk.
        
        Args:
            viewer: The CSV viewer to save
            file_path: Path to save to
            
        Raises:
            OSError: If file cannot be written
        """
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=viewer.delimiter)
        writer.writerow(viewer._header_cache)
        for row_index in range(len(viewer.rows)):
            writer.writerow(viewer._row_values_at(row_index))
        
        FileManager.write_text_file(file_path, buffer.getvalue().rstrip("\n"))
        viewer.file_path = file_path
        viewer.mark_saved()

    @staticmethod
    def csv_viewer_to_text(viewer: CsvViewer) -> str:
        """Convert CSV viewer content to text representation.
        
        Args:
            viewer: The CSV viewer
            
        Returns:
            CSV content as delimited text
        """
        lines = []
        for row_index in range(len(viewer.rows)):
            values = viewer._row_values_at(row_index)
            lines.append(viewer.delimiter.join(values))
        return "\n".join(lines)
