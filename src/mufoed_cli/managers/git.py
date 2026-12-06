"""Git through the ``git`` command (no Textual, no extra dependency)."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, replace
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


# ==================== History (git log) ====================

LOG_LIMIT = 1000
"""Most commits the history screen loads."""

LOG_TIMEOUT_SECONDS = REMOTE_TIMEOUT_SECONDS
"""Longest ``git log --graph`` may run (big repositories with every branch)."""

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_MERGED_PR = re.compile(r"^Merge pull request #(\d+)\b")
_SQUASHED_PR = re.compile(r"\(#(\d+)\)\s*$")

_LOG_FIELDS = ("%H", "%h", "%P", "%an", "%ae", "%ad", "%cn", "%D", "%s")
_LOG_FORMAT = "--format=" + _RECORD + _FIELD.join(_LOG_FIELDS)
_DATE_FORMAT = "--date=format:%Y-%m-%d %H:%M"


def strip_ansi(text: str) -> str:
    return _ANSI.sub("", text)


def pull_request_number(subject: str) -> int | None:
    """The PR number a GitHub merge (``Merge pull request #N``) or squash (``… (#N)``) names."""
    match = _MERGED_PR.match(subject) or _SQUASHED_PR.search(subject)
    return int(match.group(1)) if match else None


@dataclass(frozen=True)
class LogEntry:
    """One commit of the history; ``graph`` holds git's graph lines (with ANSI colours).

    ``graph[0]`` is the commit's own line; the rest are the connector lines below it.
    """

    commit: str
    short: str
    parents: tuple[str, ...]
    author: str
    email: str
    date: str
    committer: str
    refs: tuple[str, ...]
    subject: str
    graph: tuple[str, ...] = ()

    @property
    def is_merge(self) -> bool:
        return len(self.parents) > 1

    @property
    def pull_request(self) -> int | None:
        return pull_request_number(self.subject)


def _parse_refs(text: str) -> tuple[str, ...]:
    return tuple(ref.strip() for ref in text.split(",") if ref.strip())


def parse_graph_log(output: str) -> list[LogEntry]:
    """Commits from ``git log [--graph] --format=<RS>%H<US>…`` output (see ``_LOG_FIELDS``).

    Lines without the record mark are graph connectors: they go to the commit above.
    """
    entries: list[LogEntry] = []
    # Not splitlines(): it also splits on the record separator.
    for line in output.split("\n"):
        graph, mark, record = line.partition(_RECORD)
        if not mark:
            if entries and strip_ansi(line).strip():
                last = entries[-1]
                entries[-1] = replace(last, graph=(*last.graph, line.rstrip()))
            continue
        fields = strip_ansi(record).split(_FIELD)
        if len(fields) != len(_LOG_FIELDS):
            continue
        commit, short, parents, author, email, date, committer, refs, subject = fields
        entries.append(
            LogEntry(
                commit=commit,
                short=short,
                parents=tuple(parents.split()),
                author=author,
                email=email,
                date=date,
                committer=committer,
                refs=_parse_refs(refs),
                subject=subject,
                graph=(graph.rstrip(),) if strip_ansi(graph).strip() else (),
            )
        )
    return entries


def log(
    repo: Path,
    *,
    all_branches: bool = True,
    path: Path | None = None,
    limit: int = LOG_LIMIT,
) -> list[LogEntry]:
    """The repository's history, newest first ([] on failure or before the first commit).

    With ``path``: the commits that touched it, following renames (no graph: git
    refuses ``--graph`` with ``--follow``).
    """
    args = ["log", f"-n{limit}", _LOG_FORMAT, _DATE_FORMAT]
    if path is None:
        args += ["--graph", "--color=always", "--date-order"]
        if all_branches:
            args.append("--all")
    else:
        args += ["--follow", "--", str(path)]
    result = run(args, repo, timeout=LOG_TIMEOUT_SECONDS)
    return parse_graph_log(result.output) if result.ok else []


@dataclass(frozen=True)
class CommitDetails:
    """Everything the history's details panel shows about one commit."""

    commit: str
    parents: tuple[str, ...]
    author: str
    email: str
    date: str
    committer: str
    committer_email: str
    committer_date: str
    refs: tuple[str, ...]
    message: str


_DETAIL_FIELDS = ("%H", "%P", "%an", "%ae", "%ad", "%cn", "%ce", "%cd", "%D", "%B")


def parse_details(output: str) -> CommitDetails | None:
    fields = output.split(_FIELD)
    if len(fields) != len(_DETAIL_FIELDS):
        return None
    commit, parents, author, email, date, committer, c_email, c_date, refs, message = fields
    return CommitDetails(
        commit=commit.strip(),
        parents=tuple(parents.split()),
        author=author,
        email=email,
        date=date,
        committer=committer,
        committer_email=c_email,
        committer_date=c_date,
        refs=_parse_refs(refs),
        message=message.strip("\n"),
    )


def commit_details(repo: Path, commit: str) -> CommitDetails | None:
    fmt = "--format=" + _FIELD.join(_DETAIL_FIELDS)
    output = run_git(["show", "-s", "--no-color", fmt, _DATE_FORMAT, commit], repo)
    return parse_details(output) if output is not None else None


@dataclass(frozen=True)
class ChangedFile:
    """A file a commit (or the working tree) changed: ``status`` is ``M A D R`` (or ``?``).

    ``old_path`` is the path before the change (differs from ``path`` for renames).
    Paths are relative to the repository, with ``/``.
    """

    status: str
    path: str
    old_path: str


def parse_name_status(output: str) -> list[ChangedFile]:
    """Files from ``git diff-tree -r -M -z --name-status`` output."""
    files: list[ChangedFile] = []
    parts = output.split("\0")
    index = 0
    while index < len(parts):
        code = parts[index].strip()
        index += 1
        if not code or not code[0].isalpha():
            continue
        letter = code[0]
        if letter in ("R", "C"):
            if index + 1 >= len(parts):
                break
            old, new = parts[index], parts[index + 1]
            index += 2
            files.append(ChangedFile("R" if letter == "R" else "A", new, old))
            continue
        if index >= len(parts):
            break
        name = parts[index]
        index += 1
        status = letter if letter in ("A", "D") else "M"
        files.append(ChangedFile(status, name, name))
    return files


def changed_files(repo: Path, commit: str, parent: str | None) -> list[ChangedFile]:
    """Files ``commit`` changed against ``parent`` (its first parent; None for a root)."""
    if parent is None:
        args = ["diff-tree", "-r", "-M", "-z", "--name-status", "--root", "--no-commit-id", commit]
    else:
        args = ["diff-tree", "-r", "-M", "-z", "--name-status", parent, commit]
    output = run_git(args, repo)
    return parse_name_status(output) if output else []


def parse_changes(output: str) -> list[ChangedFile]:
    """Working-tree changes from ``git status --porcelain=v1 -z`` output, deletions included."""
    files: list[ChangedFile] = []
    entries = output.split("\0")
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        code, relative = entry[:2], entry[3:]
        x = code[0]
        old = relative
        if x in ("R", "C"):
            old = entries[index] if index < len(entries) else relative
            index += 1
        if "U" in code or code in _CONFLICTS:
            status = "U"
        elif code == "??":
            status = "?"
        elif x == "R":
            status = "R"
        elif "D" in code:
            status = "D"
        elif x == "A" or x == "C":
            status = "A"
        else:
            status = "M"
        files.append(ChangedFile(status, relative, old))
    files.sort(key=lambda file: file.path.lower())
    return files


def local_changes(repo: Path) -> list[ChangedFile]:
    """Uncommitted changes of the repository (deleted and untracked files included)."""
    output = run_git(["status", "--porcelain=v1", "-z", "--untracked-files=all"], repo)
    return parse_changes(output) if output else []


def has_commits(repo: Path) -> bool:
    return run_git(["rev-parse", "--verify", "-q", "HEAD"], repo) is not None


def run_bytes(args: list[str], cwd: Path) -> bytes | None:
    """Raw stdout of ``git <args>`` (no decoding), or None on any failure."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return completed.stdout if completed.returncode == 0 else None


def show_file(repo: Path, revision: str, path: str) -> bytes | None:
    """The bytes of ``path`` (relative to the repository) in ``revision``; None if absent."""
    return run_bytes(["show", f"{revision}:{path}"], repo)


def decode_text(data: bytes) -> str | None:
    """``data`` as text, or None when it is binary (a NUL byte) or not UTF-8."""
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None
