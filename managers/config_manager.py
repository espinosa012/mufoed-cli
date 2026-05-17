"""Configuration management."""

from __future__ import annotations
import json
from pathlib import Path


class ConfigManager:
    """Manages application configuration (CSV delimiter, etc.)."""

    def __init__(self, config_path: Path | None = None):
        """Initialize the config manager.
        
        Args:
            config_path: Path to config file (defaults to config.json in current dir)
        """
        self._config_path = config_path or Path("config.json").resolve()
        self._config = self._load_config()

    @property
    def csv_delimiter(self) -> str:
        """Get the configured CSV delimiter."""
        return self._config["csv"]["delimiter"]

    @csv_delimiter.setter
    def csv_delimiter(self, value: str) -> None:
        """Set the CSV delimiter and save config.
        
        Args:
            value: New delimiter character
        """
        self._config["csv"]["delimiter"] = value
        self._save_config()

    def _load_config(self) -> dict:
        """Load configuration from disk."""
        default = {"csv": {"delimiter": ","}}
        if not self._config_path.exists():
            return default
        try:
            raw = json.loads(self._config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return default
        if not isinstance(raw, dict):
            return default
        csv_section = raw.get("csv")
        delimiter = default["csv"]["delimiter"]
        if isinstance(csv_section, dict):
            configured = csv_section.get("delimiter")
            if isinstance(configured, str) and len(configured) == 1:
                delimiter = configured
        return {"csv": {"delimiter": delimiter}}

    def _save_config(self) -> bool:
        """Save configuration to disk.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self._config_path.write_text(
                json.dumps(self._config, indent=2), 
                encoding="utf-8"
            )
            return True
        except OSError:
            return False
