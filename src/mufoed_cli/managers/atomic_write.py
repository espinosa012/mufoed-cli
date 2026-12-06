"""Atomic text file writes (openspec change safe-file-operations, design D1)."""

from __future__ import annotations

import contextlib
import os
import stat
import tempfile
from pathlib import Path


def _current_umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


def atomic_write_text(
    path: Path,
    content: str,
    *,
    encoding: str = "utf-8",
    newline: str | None = None,
) -> None:
    """Write ``content`` to ``path`` so that a failure never leaves it half-written.

    The text goes to a temporary file in the same directory, which then replaces
    the target with :func:`os.replace`. The target keeps its permission bits; a
    new file gets the usual ``0o666 & ~umask``. Writing through a symbolic link
    updates the file it points to and keeps the link.

    If the directory does not allow creating files (but the file itself is
    writable), the file is written in place instead, which is not atomic.

    Raises:
        OSError: If the file cannot be written. The original file is untouched.
    """
    target = path.resolve() if path.is_symlink() else path
    try:
        existing_mode: int | None = stat.S_IMODE(target.stat().st_mode)
    except FileNotFoundError:
        existing_mode = None

    try:
        fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    except PermissionError:
        # Directory is not writable: fall back to a direct (non-atomic) write.
        with target.open("w", encoding=encoding, newline=newline) as handle:
            handle.write(content)
        return

    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline=newline) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        mode = existing_mode if existing_mode is not None else 0o666 & ~_current_umask()
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, target)
    except BaseException:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise
