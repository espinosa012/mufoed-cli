"""Language detection from file paths."""

from __future__ import annotations

from pathlib import Path


class LanguageDetector:
    """Detects programming language from file extension."""

    @staticmethod
    def detect_language(file_path: Path) -> str | None:
        """Detect language from file path, returns None if unknown."""
        if LanguageDetector.is_env_filename(file_path.name):
            return "env"

        suffix = file_path.suffix.lower()
        language_map = {
            ".md": "markdown",
            ".py": "python",
            ".json": "json",
            ".toml": "toml",
            ".yaml": "yaml",
            ".yml": "yaml",
            ".html": "html",
            ".css": "css",
            ".js": "javascript",
            ".ts": "typescript",
            ".sh": "bash",
            ".sql": "sql",
        }
        return language_map.get(suffix)

    @staticmethod
    def is_env_filename(name: str) -> bool:
        """Check if filename matches .env naming patterns."""
        return name == ".env" or name.startswith(".env.") or name.endswith(".env")
