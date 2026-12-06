"""Contract between the app and its editors, and the messages editors post.

Editors never call into the app: they implement :class:`EditableDocument` and
post Textual messages that bubble up to whoever hosts them (openspec change
``document-model-and-messages``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from textual.message import Message


@runtime_checkable
class EditableDocument(Protocol):
    """What the app, ``TabManager`` and ``FileManager`` need from an editor."""

    file_path: Path | None

    @property
    def display_name(self) -> str:
        """File name, or the untitled name (``untitled-N``) when there is no path."""
        ...

    @property
    def dirty(self) -> bool:
        """Whether the content differs from the last saved state."""
        ...

    @dirty.setter
    def dirty(self, value: bool) -> None:
        """``dirty = False`` is used by the discard flow before the tab is removed."""
        ...

    @property
    def is_read_only(self) -> bool:
        """Whether saving is disallowed (e.g. PDF text)."""
        ...

    @property
    def write_newline(self) -> str | None:
        """``newline`` argument for writing: ``None`` translates, ``""`` writes verbatim."""
        ...

    def text_to_save(self) -> str:
        """Exact text to write to disk."""
        ...

    def saved_as(self, path: Path) -> None:
        """Update path and saved state after the text was written to ``path``."""
        ...


class DocumentStateChanged(Message):
    """An editor's dirty state or path changed (the tab label may need updating)."""

    def __init__(self, document: EditableDocument) -> None:
        self.document = document
        super().__init__()


class CloseRequested(Message):
    """An editor asks to close the tab that contains it (``Ctrl+W``)."""


class ColumnWidthsChanged(Message):
    """A CSV editor's column widths changed and should be persisted."""

    def __init__(self, file_path: Path, widths: list[int]) -> None:
        self.file_path = file_path
        self.widths = list(widths)
        super().__init__()
