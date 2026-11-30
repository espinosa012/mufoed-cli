"""Read-only git queries through the ``git`` command (no Textual, no extra dependency)."""

from __future__ import annotations

import subprocess
from pathlib import Path

GIT_TIMEOUT_SECONDS = 5
"""Longest a git command may run before it is treated as failed."""

STATUS_LETTERS = ("M", "A", "?", "U", "R")
"""The marks ``status`` returns: modified, added, untracked, conflicted, renamed."""

_CONFLICTS = {"AA", "DD"}


def run_git(args: list[str], cwd: Path, *, ok_codes: tuple[int, ...] = (0,)) -> str | None:
    """stdout of ``git <args>`` in ``cwd``, or None if git is missing, fails or times out."""
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode not in ok_codes:
        return None
    return completed.stdout


def repo_root(path: Path) -> Path | None:
    """Top folder of the repository containing ``path``, or None."""
    folder = path if path.is_dir() else path.parent
    output = run_git(["rev-parse", "--show-toplevel"], folder)
    if not output or not output.strip():
        return None
    return Path(output.strip()).resolve()


def parse_status(output: str, repo: Path) -> dict[Path, str]:
    """Absolute path -> mark, from ``git status --porcelain=v1 -z`` output."""
    result: dict[Path, str] = {}
    entries = output.split("\0")
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        code, relative = entry[:2], entry[3:]
        x, y = code[0], code[1]
        if x == "R" or x == "C":
            index += 1  # The next entry is the original path.
        if "U" in code or code in _CONFLICTS:
            mark = "U"
        elif code == "??":
            mark = "?"
        elif x == "R":
            mark = "R"
        elif x == "A":
            mark = "A"
        elif "M" in code or x == "C":
            mark = "M"
        else:
            continue  # Deleted entries are not on disk.
        if y == "D" and mark == "M":
            continue
        result[(repo / relative).resolve()] = mark
    return result


def status(repo: Path) -> dict[Path, str]:
    """The marks of the repository's changed files ({} if git fails)."""
    output = run_git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], repo)
    return parse_status(output, repo) if output else {}


def is_tracked(repo: Path, path: Path) -> bool:
    return run_git(["ls-files", "--error-unmatch", "--", str(path)], repo) is not None


def diff(repo: Path, path: Path) -> str | None:
    """``path``'s diff against HEAD (untracked: the whole file as added); None on failure."""
    if is_tracked(repo, path):
        return run_git(["diff", "HEAD", "--", str(path)], repo)
    # --no-index exits with 1 when the files differ.
    return run_git(["diff", "--no-index", "--", "/dev/null", str(path)], repo, ok_codes=(0, 1))
