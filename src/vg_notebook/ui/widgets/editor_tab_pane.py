"""Type-safe wrappers for Textual widgets with custom attributes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from textual.timer import Timer
from textual.widgets import TabPane

from .markdown_preview import MarkdownPreview

if TYPE_CHECKING:
    from vg_notebook.editor import EditorTextArea
    from vg_notebook.editors.csv_editor import CsvEditor


class EditorTabPane(TabPane):
    """TabPane wrapper with type-safe editor attributes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vg_editor: EditorTextArea | CsvEditor | None = None
        self.preview: MarkdownPreview | None = None
        """The rendered Markdown, shown instead of the editor or (``split``) beside it."""
        self.split = False
        """Whether the preview is shown beside the editor (live split view)."""
        self.split_timer: Timer | None = None
        """Pending refresh of the split preview after an edit."""

    @property
    def previewing(self) -> bool:
        """Whether the Markdown preview replaces the editor (not in the split view)."""
        return self.preview is not None and not self.split

    def focus_content(self) -> None:
        """Focus what the tab shows: its preview, or its editor (also in the split view)."""
        if self.preview is not None and not self.split:
            self.preview.focus()
        elif self._vg_editor is not None:
            self._vg_editor.focus()

    @property
    def editor(self) -> EditorTextArea | CsvEditor | None:
        """Get the current editor or viewer."""
        return self._vg_editor

    @editor.setter
    def editor(self, value: EditorTextArea | CsvEditor | None) -> None:
        """Set the current editor or viewer."""
        self._vg_editor = value
