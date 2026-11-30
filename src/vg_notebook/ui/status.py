"""Status bar text for the active tab (pure functions, no app access)."""

from __future__ import annotations

from rich.text import Text
from textual.widgets import TextArea

from vg_notebook.editing.languages import support_for_language
from vg_notebook.editor import EditorTextArea
from vg_notebook.editors.csv_editor import CsvEditor
from vg_notebook.managers.git import BranchInfo

CSV_LABEL = "CSV"
PREVIEW_VALUES = 5
PREVIEW_CHARS = 30


def text_status(line: int, column: int, language_label: str, selected: int) -> str:
    """``Ln 12, Col 5 | Markdown`` plus ``| 4 selected`` when there is a selection."""
    status = f"Ln {line}, Col {column} | {language_label}"
    if selected:
        status += f" | {selected} selected"
    return status


def preview_status(language_label: str) -> str:
    """``Preview | Markdown`` while a tab shows its rendered preview."""
    return f"Preview | {language_label}"


def csv_grid_status(rows: int, row: int, values: list[str], *, header: bool = False) -> Text:
    """``Rows: 50 | Row: 4 | <preview>`` for the CSV table (``row`` counts from 1).

    With ``header`` (a header cell is selected): ``Rows: 50 | Header | <preview>``.
    """
    status = Text(f"Rows: {rows} | Header" if header else f"Rows: {rows} | Row: {row}")
    preview = " | ".join(str(value) for value in values[:PREVIEW_VALUES])
    if len(preview) > PREVIEW_CHARS:
        preview = preview[:PREVIEW_CHARS] + "..."
    if preview:
        status.append(" | ")
        status.append(preview)
    return status


def _text_area_status(text_area: TextArea, language_label: str) -> str:
    line, column = text_area.cursor_location
    return text_status(line + 1, column + 1, language_label, len(text_area.selected_text))


def status_for(content: object) -> str | Text:
    """The status bar text for the content of the active tab (``""`` for none)."""
    if isinstance(content, EditorTextArea):
        return _text_area_status(content, support_for_language(content.language).label)
    if isinstance(content, CsvEditor):
        if content.current_view == "raw":
            raw = content.raw_editor
            return _text_area_status(raw, CSV_LABEL) if raw is not None else ""
        data = content.data
        grid = content.grid
        if grid is not None and grid.header_column is not None:
            return csv_grid_status(len(data), 0, content.header, header=True)
        if not data:
            return csv_grid_status(0, 0, [])
        row = grid.cursor_row if grid is not None else 0
        values = data[row] if row < len(data) else []
        return csv_grid_status(len(data), row + 1, values)
    return ""


def branch_status(info: BranchInfo) -> str:
    """``git: main ↑2 ↓1``, ``git: main (no commits)`` or ``git: (a1b2c3d)`` when detached."""
    if info.name is None:
        label = f"({(info.commit or '')[:7]})"
    else:
        label = info.name
        if info.commit is None:
            label += " (no commits)"
    if info.ahead:
        label += f" ↑{info.ahead}"
    if info.behind:
        label += f" ↓{info.behind}"
    return f"git: {label}"
