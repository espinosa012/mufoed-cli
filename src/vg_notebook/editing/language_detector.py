"""Language detection from file paths (facade over the language registry)."""

from __future__ import annotations

from pathlib import Path


class LanguageDetector:
    """Detects the editor language of a file from its name."""

    @staticmethod
    def detect_language(file_path: Path) -> str | None:
        """Language name for ``file_path``, or None if unknown."""
        from vg_notebook.editing.languages import support_for_path

        support = support_for_path(file_path)
        return support.name if support is not None else None

    @staticmethod
    def is_env_filename(name: str) -> bool:
        """Check if filename matches .env naming patterns."""
        from vg_notebook.editing.languages import is_env_filename

        return is_env_filename(name)
