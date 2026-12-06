"""Where the app keeps its own files: the per-user configuration folder (no Textual).

The folder is resolved on every call, so tests (and users with several profiles) can
point it elsewhere with ``MUFOED_CLI_CONFIG_DIR``. Nothing here creates folders.
"""

from __future__ import annotations

import os
from pathlib import Path

ENV_VAR = "MUFOED_CLI_CONFIG_DIR"
"""Environment variable naming the configuration folder itself (no suffix added)."""
APP_DIR_NAME = "mufoed-cli"
CONFIG_FILENAME = "config.json"
USER_THEME_FILENAME = "theme.json"
BACKUP_DIR_NAME = "backups"


def config_dir() -> Path:
    """The user's configuration folder.

    ``$MUFOED_CLI_CONFIG_DIR``, else ``$XDG_CONFIG_HOME/mufoed-cli``, else
    ``~/.config/mufoed-cli`` (on every OS). Empty variables are ignored, and so is a
    relative ``XDG_CONFIG_HOME`` (as the XDG spec says). The working directory never
    matters.
    """
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / APP_DIR_NAME
    return Path.home() / ".config" / APP_DIR_NAME


def config_file() -> Path:
    """The settings file, ``config.json`` in the configuration folder."""
    return config_dir() / CONFIG_FILENAME


def user_theme_file() -> Path:
    """The user's theme layer, ``theme.json`` in the configuration folder."""
    return config_dir() / USER_THEME_FILENAME


def backup_dir() -> Path:
    """The folder for backups of unsaved text, ``backups/`` in the configuration folder."""
    return config_dir() / BACKUP_DIR_NAME


def ensure_parent(path: Path) -> None:
    """Create ``path``'s parent folders if they are missing.

    Raises:
        OSError: If a folder cannot be created.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
