"""Git through the ``git`` command (no Textual, no extra dependency)."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

GIT_TIMEOUT_SECONDS = 5
"""Longest a git command may run before it is treated as failed."""

STATUS_LETTERS = ("M", "A", "?", "U", "R")
"""The marks ``status`` returns: modified, added, untracked, conflicted, renamed."""

_CONFLICTS = {"AA", "DD"}


REMOTE_TIMEOUT_SECONDS = 60
"""Longest a push or pull may run."""

_RECORD = "\x1e"
_FIELD = "\x1f"


@dataclass(frozen=True)
class GitResult:
    """Outcome of a git command: ``output`` is stdout, ``error`` a one-line reason."""

    ok: bool
    output: str = ""
    error: str = ""


@dataclass(frozen=True)
class FileVersion:
    """One commit of a file's history; ``path`` is the file's path in that commit."""

    commit: str
    short: str
    date: str
    subject: str
    path: str


def run(
    args: list[str],
    cwd: Path,
    *,
    ok_codes: tuple[int, ...] = (0,),
    timeout: float = GIT_TIMEOUT_SECONDS,
) -> GitResult:
    """Run ``git <args>`` in ``cwd`` without ever prompting for credentials."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=timeout,
            check=False,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return GitResult(False, error=f"git {args[0]} timed out")
    except (OSError, subprocess.SubprocessError) as error:
        return GitResult(False, error=f"git is not available: {error}")
    # Bytes, decoded here: text=True would turn CRLF into LF in file contents.
    stdout = completed.stdout.decode("utf-8", errors="replace")
    if completed.returncode not in ok_codes:
        stderr = completed.stderr.decode("utf-8", errors="replace")
        lines = [line for line in (stderr or stdout).splitlines() if line.strip()]
        reason = lines[-1].strip() if lines else f"git {args[0]} failed"
        return GitResult(False, output=stdout, error=reason)
    try:
        return GitResult(True, output=completed.stdout.decode("utf-8"))
    except UnicodeDecodeError:
        return GitResult(False, output=stdout, error="not UTF-8 text")


def run_git(args: list[str], cwd: Path, *, ok_codes: tuple[int, ...] = (0,)) -> str | None:
    """stdout of ``git <args>`` in ``cwd``, or None if git is missing, fails or times out."""
    result = run(args, cwd, ok_codes=ok_codes)
    return result.output if result.ok else None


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


def commit_all(repo: Path, message: str) -> GitResult:
    """Stage every change and commit it; ``output`` is the new short hash."""
    staged = run(["add", "-A"], repo)
    if not staged.ok:
        return staged
    committed = run(["commit", "-q", "-m", message], repo)
    if not committed.ok:
        return committed
    head = run(["rev-parse", "--short", "HEAD"], repo)
    return GitResult(True, output=head.output.strip())


def push(repo: Path) -> GitResult:
    return run(["push"], repo, timeout=REMOTE_TIMEOUT_SECONDS)


def pull(repo: Path) -> GitResult:
    """Fast-forward only: never leaves a half-done merge."""
    return run(["pull", "--ff-only"], repo, timeout=REMOTE_TIMEOUT_SECONDS)


def discard(repo: Path, path: Path) -> GitResult:
    """Put ``path`` back to its HEAD version (index and working tree)."""
    return run(["restore", "--source=HEAD", "--staged", "--worktree", "--", str(path)], repo)


def parse_log(output: str) -> list[FileVersion]:
    """Versions from ``log --name-only --format=<RS>%H<US>%h<US>%ad<US>%s`` output."""
    versions: list[FileVersion] = []
    for record in output.split(_RECORD):
        lines = [line for line in record.splitlines() if line.strip()]
        if not lines:
            continue
        fields = lines[0].split(_FIELD)
        if len(fields) != 4 or len(lines) < 2:
            continue
        commit, short, date, subject = fields
        versions.append(FileVersion(commit, short, date, subject, lines[-1].strip()))
    return versions


def file_log(repo: Path, path: Path, *, limit: int = 100) -> list[FileVersion]:
    """Commits that touched ``path``, newest first, following renames ([] on failure)."""
    fmt = f"--format={_RECORD}%H{_FIELD}%h{_FIELD}%ad{_FIELD}%s"
    args = ["log", "--follow", "--name-only", "--date=short", f"-n{limit}", fmt, "--", str(path)]
    output = run_git(args, repo)
    return parse_log(output) if output else []


def show_version(repo: Path, version: FileVersion) -> str | None:
    """The file's text in ``version`` (None if git fails or it is not text)."""
    return run_git(["show", f"{version.commit}:{version.path}"], repo)


@dataclass(frozen=True)
class BranchInfo:
    """Current branch (None when detached), HEAD commit (None before the first one)."""

    name: str | None
    commit: str | None
    ahead: int = 0
    behind: int = 0


def parse_branch(output: str) -> BranchInfo | None:
    """Branch headers of ``git status --porcelain=v2 --branch`` output."""
    name: str | None = None
    commit: str | None = None
    ahead = behind = 0
    seen = False
    for line in output.splitlines():
        if not line.startswith("# branch."):
            continue
        seen = True
        key, _, value = line[len("# branch.") :].partition(" ")
        if key == "oid":
            commit = None if value == "(initial)" else value
        elif key == "head":
            name = None if value == "(detached)" else value
        elif key == "ab":
            for part in value.split():
                if part[1:].isdigit():
                    if part[0] == "+":
                        ahead = int(part[1:])
                    elif part[0] == "-":
                        behind = int(part[1:])
    return BranchInfo(name, commit, ahead, behind) if seen else None


def branch_info(repo: Path) -> BranchInfo | None:
    """The repository's branch and how far it is from its upstream (None if git fails)."""
    output = run_git(["status", "--porcelain=v2", "--branch", "--untracked-files=no"], repo)
    return parse_branch(output) if output else None
