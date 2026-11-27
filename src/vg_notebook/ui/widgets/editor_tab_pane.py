"""Type-safe wrappers for Textual widgets with custom attributes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.widgets import TabPane

if TYPE_CHECKING:
    from vg_notebook.editor import EditorTextArea
    from vg_notebook.editors.csv_editor import CsvEditor


class EditorTabPane(TabPane):
    """TabPane wrapper with type-safe editor attributes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vg_editor: EditorTextArea | CsvEditor | None = None

    @property
    def editor(self) -> EditorTextArea | CsvEditor | None:
        """Get the current editor or viewer."""
        return self._vg_editor

    @editor.setter
    def editor(self, value: EditorTextArea | CsvEditor | None) -> None:
        """Set the current editor or viewer."""
        self._vg_editor = value
