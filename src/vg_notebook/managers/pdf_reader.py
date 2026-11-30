"""PDF reader run as a separate process: ``python -m vg_notebook.managers.pdf_reader <path>``.

``pdfplumber`` is pure Python, so extracting a PDF in a thread holds the GIL and stalls the
UI. The app runs this module with ``subprocess`` instead (not ``multiprocessing``: while the
app runs, Textual replaces ``sys.stderr`` and ``multiprocessing`` cannot start its helper).

It writes one JSON object to stdout: ``{"text": ...}`` or ``{"error": ...}``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from vg_notebook.managers.file_manager import FileManager


def main(argv: list[str]) -> int:
    """Extract the PDF named by ``argv[1]`` and print the JSON result."""
    if len(argv) != 2:
        sys.stderr.write("usage: python -m vg_notebook.managers.pdf_reader <file.pdf>\n")
        return 2
    try:
        payload = {"text": FileManager.extract_pdf_text(Path(argv[1]))}
    except RuntimeError as error:
        payload = {"error": str(error)}
    sys.stdout.write(json.dumps(payload))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
