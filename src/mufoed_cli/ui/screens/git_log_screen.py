"""Full-screen git history, in the spirit of JetBrains' Git Log tool window."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rich.text import Text
from textual import events, on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.coordinate import Coordinate
from textual.screen import ModalScreen
from textual.widgets import DataTable, Input, OptionList, Static
from textual.widgets.data_table import CellDoesNotExist, RowDoesNotExist
from textual.widgets.option_list import Option

from mufoed_cli.editing.keys import KeyEnum
from mufoed_cli.managers import git
from mufoed_cli.theme.builder import DiffStyles, load_diff_styles
from mufoed_cli.ui.screens.diff_screen import DiffScreen

LOCAL_KEY = "local"
"""Row key of the "Local changes" row."""

SUBJECT_WIDTH = 72
"""Longest subject shown in the table (the details panel has the whole message)."""

MIN_SUBJECT_WIDTH = 20
AUTHOR_WIDTH = 20
"""Widest the author column gets (longer names are cut)."""
DATE_WIDTH = 16
"""``YYYY-MM-DD HH:MM``."""

FILTER_PLACEHOLDER = "Filter: message, author, hash, branch, tag or PR"

HINT = (
    "Enter: Files / Diff  /: Filter  b: All branches / current  m: Merges & PRs  "
    "Tab: Next pane  Esc: Close"
)


@dataclass(frozen=True)
class HistoryData:
    """What the screen loads in a thread: the commits and the uncommitted changes."""

    entries: list[git.LogEntry]
    local: list[git.ChangedFile]


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def entry_matches(entry: git.LogEntry, query: str) -> bool:
    """Whether the filter text ``query`` (lower case) appears in one of the entry's fields."""
    if not query:
        return True
    fields = [entry.subject, entry.author, entry.email, entry.short, " ".join(entry.refs)]
    if entry.pull_request is not None:
        fields.append(f"PR #{entry.pull_request}")
    return entry.commit.startswith(query) or any(query in field.lower() for field in fields)


class GitLogScreen(ModalScreen[None]):
    """Commits of ``repo`` (or of ``path`` only), their details and changed files."""

    CSS = """
    GitLogScreen {
        background: $background;
    }
    #log-screen {
        width: 100%;
        height: 100%;
    }
    #log-header {
        height: 1;
        padding: 0 1;
        background: $panel;
        text-style: bold;
    }
    #log-filter {
        height: 3;
    }
    #log-body {
        height: 1fr;
    }
    #log-table {
        width: 2fr;
        height: 100%;
    }
    #log-side {
        width: 1fr;
        height: 100%;
        border-left: solid $panel;
    }
    #log-details {
        height: 1fr;
        padding: 0 1;
    }
    #log-files-title {
        height: 1;
        padding: 0 1;
        background: $panel;
    }
    #log-files {
        height: 1fr;
        border: none;
    }
    #log-hint {
        height: 1;
        padding: 0 1;
        color: $text-muted;
    }
    """

    BINDINGS = [
        Binding("slash", "focus_filter", "Filter", show=False),
        Binding("b", "toggle_branches", "All branches / current", show=False),
        Binding("m", "toggle_merges", "Merges & PRs", show=False),
    ]

    def __init__(self, repo: Path, *, path: Path | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.path = path
        self.all_branches = True
        self.merges_only = False
        self.filter_text = ""
        self.entries: list[git.LogEntry] = []
        self.local: list[git.ChangedFile] = []
        self.loaded = False
        self.shown: list[git.LogEntry] = []
        self.selected: str | None = None
        self.details: git.CommitDetails | None = None
        self.files: list[git.ChangedFile] = []
        self.files_for: str | None = None
        self.diff_styles: DiffStyles = load_diff_styles()

    # ==================== Layout ====================

    def compose(self) -> ComposeResult:
        with Vertical(id="log-screen"):
            yield Static("Git log · Loading…", id="log-header", markup=False)
            yield Input(placeholder=FILTER_PLACEHOLDER, id="log-filter")
            with Horizontal(id="log-body"):
                table: DataTable[Text | str] = DataTable(id="log-table", cursor_type="row")
                yield table
                with Vertical(id="log-side"):
                    with VerticalScroll(id="log-details"):
                        yield Static("", id="log-details-text", markup=False)
                    yield Static("Changed files", id="log-files-title")
                    yield OptionList(id="log-files")
            yield Static(HINT, id="log-hint")

    @property
    def table(self) -> DataTable[Text | str]:
        return self.query_one("#log-table", DataTable)

    @property
    def file_list(self) -> OptionList:
        return self.query_one("#log-files", OptionList)

    def on_mount(self) -> None:
        self.table.focus()
        self.reload()

    # ==================== Loading ====================

    @property
    def relative_path(self) -> str | None:
        if self.path is None:
            return None
        return (
            self.path.relative_to(self.repo).as_posix()
            if self.path.is_relative_to(self.repo)
            else str(self.path)
        )

    def reload(self) -> None:
        """Read the history again in a thread (git log can take a while)."""
        repo, path, all_branches = self.repo, self.path, self.all_branches
        relative = self.relative_path

        def work() -> None:
            entries = git.log(repo, all_branches=all_branches, path=path)
            local = git.local_changes(repo)
            if relative is not None:
                local = [f for f in local if relative in (f.path, f.old_path)]
            self.app.call_from_thread(self._loaded, HistoryData(entries, local))

        self.run_worker(work, thread=True, group="git-log", exclusive=True)

    def _loaded(self, data: HistoryData) -> None:
        self.entries = data.entries
        self.local = data.local
        self.loaded = True
        self.refresh_rows()

    # ==================== Rows ====================

    @property
    def show_graph(self) -> bool:
        return self.path is None and not self.filter_text and not self.merges_only

    @property
    def scope(self) -> str:
        if self.relative_path is not None:
            return self.relative_path
        return "all branches" if self.all_branches else "current branch"

    def header(self) -> str:
        if not self.loaded:
            return "Git log · Loading…"
        parts = [f"Git log · {self.scope} · {_plural(len(self.shown), 'commit')}"]
        if self.merges_only:
            parts.append("merges & PRs")
        if self.filter_text:
            parts.append(f'filter "{self.filter_text}"')
        return " · ".join(parts)

    def _refs_text(self, refs: tuple[str, ...]) -> Text:
        text = Text()
        styles = self.diff_styles
        for ref in refs:
            if ref.startswith("tag: "):
                label, style = ref[len("tag: ") :], styles.tag
            elif ref.startswith("HEAD"):
                label, style = ref, styles.head
            else:
                label, style = ref, styles.refs
            text.append(f"[{label}]", style)
            text.append(" ")
        return text

    def subject_text(self, entry: git.LogEntry) -> Text:
        text = self._refs_text(entry.refs)
        text.no_wrap = True  # Graph rows are taller: never wrap into the second line.
        text.overflow = "ellipsis"
        if entry.pull_request is not None:
            text.append(f"PR #{entry.pull_request}", self.diff_styles.pull_request)
            text.append(" ")
        subject = entry.subject
        if len(subject) > SUBJECT_WIDTH:
            subject = subject[: SUBJECT_WIDTH - 1] + "…"
        text.append(subject, self.diff_styles.merge if entry.is_merge else "")
        return text

    def _visible_entries(self) -> list[git.LogEntry]:
        query = self.filter_text.lower()
        return [
            entry
            for entry in self.entries
            if entry_matches(entry, query)
            and (not self.merges_only or entry.is_merge or entry.pull_request is not None)
        ]

    def _show_local(self) -> bool:
        if not self.local or self.merges_only:
            return False
        return not self.filter_text or self.filter_text.lower() in "local changes"

    def refresh_rows(self) -> None:
        """Fill the table from ``entries`` and the filters, keeping the selected row."""
        table = self.table
        keep = self.selected
        self.shown = self._visible_entries()
        graph = self.show_graph
        table.clear(columns=True)
        if graph:
            table.add_column("", key="graph")
        table.add_column("Subject", key="subject", width=self._subject_width(graph))
        table.add_column("Author", key="author", width=self._author_width())
        table.add_column("Date", key="date")
        table.add_column("Hash", key="hash")
        if self._show_local():
            cells: list[Text | str] = [
                Text(f"Local changes ({_plural(len(self.local), 'file')})", style="bold"),
                "",
                "",
                "",
            ]
            table.add_row(*([""] if graph else []), *cells, key=LOCAL_KEY)
        for entry in self.shown:
            cells = [self.subject_text(entry), entry.author, entry.date, entry.short]
            if graph:
                lines = entry.graph or ("",)
                graph_cell = Text("\n").join(Text.from_ansi(line) for line in lines)
                table.add_row(graph_cell, *cells, key=entry.commit, height=len(lines))
            else:
                table.add_row(*cells, key=entry.commit)
        self.query_one("#log-header", Static).update(self.header())
        if table.row_count == 0:
            self._show_details(None)
            return
        row = 0
        if keep is not None:
            try:
                row = table.get_row_index(keep)
            except RowDoesNotExist:
                row = 0
        table.move_cursor(row=row, animate=False)
        self._select_row(row)

    def _author_width(self) -> int:
        return min(max((len(entry.author) for entry in self.shown), default=6), AUTHOR_WIDTH)

    def _subject_width(self, graph: bool) -> int:
        """What is left for the subject once graph, author, date and hash fit."""
        widths = [self._author_width(), DATE_WIDTH]
        widths.append(max((len(entry.short) for entry in self.shown), default=7))
        if graph:
            lines = (git.strip_ansi(line) for entry in self.shown for line in entry.graph)
            widths.append(max((len(line) for line in lines), default=1))
        # Two cells of padding per column, one for the scrollbar.
        used = sum(widths) + 2 * (len(widths) + 1) + 2
        available = self.table.scrollable_content_region.width or 120
        return max(available - used, MIN_SUBJECT_WIDTH)

    def on_resize(self) -> None:
        if self.loaded:
            self.refresh_rows()

    def _row_key(self, row: int) -> str | None:
        try:
            key = self.table.coordinate_to_cell_key(Coordinate(row, 0)).row_key
        except CellDoesNotExist:
            return None
        return key.value

    def _select_row(self, row: int) -> None:
        key = self._row_key(row)
        if key is None or (key == self.selected and self.files_for == key):
            return
        self.selected = key
        self._show_details(key)

    # ==================== Details ====================

    def entry(self, commit: str) -> git.LogEntry | None:
        return next((entry for entry in self.entries if entry.commit == commit), None)

    def _show_details(self, key: str | None) -> None:
        if key is None:
            self._set_details(Text("No commits"), [], None)
            return
        if key == LOCAL_KEY:
            text = Text("Local changes", style="bold")
            text.append(f"\n\n{_plural(len(self.local), 'file')} not committed")
            self._set_details(text, self.local, key)
            return
        repo = self.repo
        entry = self.entry(key)
        parent = entry.parents[0] if entry and entry.parents else None

        def work() -> None:
            details = git.commit_details(repo, key)
            files = git.changed_files(repo, key, parent)
            self.app.call_from_thread(self._details_loaded, key, details, files)

        self.run_worker(work, thread=True, group="git-log-details", exclusive=True)

    def _details_loaded(
        self, key: str, details: git.CommitDetails | None, files: list[git.ChangedFile]
    ) -> None:
        if key != self.selected:
            return
        self.details = details
        self._set_details(self.details_text(details), files, key)

    def details_text(self, details: git.CommitDetails | None) -> Text:
        if details is None:
            return Text("Cannot read this commit")
        styles = self.diff_styles
        text = Text()
        text.append("commit ", styles.line_number)
        text.append(details.commit, "bold")
        text.append(f"\nAuthor: {details.author} <{details.email}>")
        text.append(f"\nDate:   {details.date}")
        if (details.committer, details.committer_email) != (details.author, details.email):
            text.append(f"\nCommitter: {details.committer} <{details.committer_email}>")
            text.append(f"\nCommitted: {details.committer_date}")
        if details.parents:
            label = "Parents" if len(details.parents) > 1 else "Parent"
            text.append(f"\n{label}: " + " ".join(parent[:7] for parent in details.parents))
            if len(details.parents) > 1:
                text.append("  (merge)", styles.merge)
        if details.refs:
            text.append("\nRefs:   ")
            text.append_text(self._refs_text(details.refs))
        subject = details.message.splitlines()[0] if details.message else ""
        number = git.pull_request_number(subject)
        if number is not None:
            text.append("\n")
            text.append(f"PR #{number}", styles.pull_request)
        text.append("\n\n")
        text.append(details.message)
        return text

    def _set_details(self, text: Text, files: list[git.ChangedFile], key: str | None) -> None:
        self.files = files
        self.files_for = key
        self.query_one("#log-details-text", Static).update(text)
        self.query_one("#log-details", VerticalScroll).scroll_home(animate=False)
        title = f"Changed files ({len(files)})" if key is not None else "Changed files"
        self.query_one("#log-files-title", Static).update(title)
        options = self.file_list
        options.clear_options()
        options.add_options(
            [Option(self.file_label(file), id=str(index)) for index, file in enumerate(files)]
        )
        if files:
            options.highlighted = 0

    def file_label(self, file: git.ChangedFile) -> Text:
        text = Text(file.status, self.diff_styles.marks.get(file.status, ""))
        if file.status == "R" and file.old_path != file.path:
            text.append(f" {file.old_path} → {file.path}")
        else:
            text.append(f" {file.path}")
        return text

    def details_plain(self) -> str:
        """The details panel's text (for tests)."""
        return str(self.query_one("#log-details-text", Static).render())

    # ==================== Events ====================

    @on(DataTable.RowHighlighted, "#log-table")
    def _row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        self._select_row(event.cursor_row)

    @on(DataTable.RowSelected, "#log-table")
    def _row_selected(self, event: DataTable.RowSelected) -> None:
        if self.files and self.files_for == self.selected:
            self.file_list.focus()

    @on(Input.Changed, "#log-filter")
    def _filter_changed(self, event: Input.Changed) -> None:
        self.filter_text = event.value.strip()
        if self.loaded:
            self.refresh_rows()

    @on(Input.Submitted, "#log-filter")
    def _filter_submitted(self) -> None:
        self.table.focus()

    @on(OptionList.OptionSelected, "#log-files")
    def _file_chosen(self, event: OptionList.OptionSelected) -> None:
        index = int(event.option.id or 0)
        if 0 <= index < len(self.files) and self.selected is not None:
            self.open_diff(self.selected, self.files[index])

    def action_focus_filter(self) -> None:
        self.query_one("#log-filter", Input).focus()

    def action_toggle_branches(self) -> None:
        if self.path is not None:
            return
        self.all_branches = not self.all_branches
        self.loaded = False
        self.query_one("#log-header", Static).update(self.header())
        self.reload()

    def action_toggle_merges(self) -> None:
        self.merges_only = not self.merges_only
        if self.loaded:
            self.refresh_rows()

    def on_key(self, event: events.Key) -> None:
        if event.key == KeyEnum.ESCAPE:
            event.stop()
            event.prevent_default()
            self.dismiss(None)

    # ==================== Diff ====================

    def open_diff(self, key: str, file: git.ChangedFile) -> None:
        """Read both versions of ``file`` in a thread, then show them side by side."""
        repo = self.repo
        entry = None if key == LOCAL_KEY else self.entry(key)
        if key != LOCAL_KEY and entry is None:
            return
        title = file.path if file.old_path == file.path else f"{file.old_path} → {file.path}"

        def work() -> None:
            if entry is None:
                old_bytes = b""
                if file.status not in ("?", "A") and git.has_commits(repo):
                    old_bytes = git.show_file(repo, "HEAD", file.old_path) or b""
                disk = repo / file.path
                try:
                    new_bytes = disk.read_bytes() if disk.is_file() else b""
                except OSError:
                    new_bytes = b""
                labels = ("HEAD", "Working tree")
            else:
                parent = entry.parents[0] if entry.parents else None
                old_bytes = b""
                if parent is not None and file.status != "A":
                    old_bytes = git.show_file(repo, parent, file.old_path) or b""
                new_bytes = b""
                if file.status != "D":
                    new_bytes = git.show_file(repo, entry.commit, file.path) or b""
                labels = (parent[:7] if parent else "(none)", entry.short)
            old = git.decode_text(old_bytes)
            new = git.decode_text(new_bytes)
            self.app.call_from_thread(self._show_diff, title, old, new, labels)

        self.run_worker(work, thread=True, group="git-log-diff", exclusive=True)

    def _show_diff(
        self, title: str, old: str | None, new: str | None, labels: tuple[str, str]
    ) -> None:
        self.app.push_screen(DiffScreen(title, old, new, old_label=labels[0], new_label=labels[1]))
