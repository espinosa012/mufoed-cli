"""Type-safe wrappers for Textual widgets with custom attributes."""

from __future__ import annotations
from typing import TYPE_CHECKING

from textual.widgets import TabPane

if TYPE_CHECKING:
    from editor import EditorTextArea, CsvViewer


class EditorTabPane(TabPane):
    """TabPane wrapper with type-safe editor attributes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vg_editor: EditorTextArea | CsvViewer | None = None
        self._vg_raw_editor: CsvViewer | None = None

    @property
    def editor(self) -> EditorTextArea | CsvViewer | None:
        """Get the current editor or viewer."""
        return self._vg_editor

    @editor.setter
    def editor(self, value: EditorTextArea | CsvViewer | None) -> None:
        """Set the current editor or viewer."""
        self._vg_editor = value

    @property
    def raw_csv_editor(self) -> CsvViewer | None:
        """Get the raw CSV editor (when in text view mode)."""
        return self._vg_raw_editor

    @raw_csv_editor.setter
    def raw_csv_editor(self, value: CsvViewer | None) -> None:
        """Set the raw CSV editor."""
        self._vg_raw_editor = value

    def has_raw_csv_editor(self) -> bool:
        """Check if this pane has a raw CSV editor stored."""
        return self._vg_raw_editor is not None

    def clear_raw_csv_editor(self) -> None:
        """Clear the raw CSV editor reference."""
        self._vg_raw_editor = None
