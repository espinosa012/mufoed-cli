# mufoed-cli

`mufoed-cli` is a terminal multi-tab notebook editor built with [Textual](https://textual.textualize.io/).
It is focused on Markdown and also handles JSON, `.env`, CSV (table and raw views) and read-only PDF.

- Multi-tab editing with unsaved-changes protection
- File explorer sidebar (ASCII icons, mouse-resizable, delete with confirmation)
- System clipboard integration
- Syntax highlighting with per-level Markdown heading colors (tree-sitter)
- Writing assists: auto-closing pairs (`( [ { "` in Markdown and plain text, plus `'` in code; typing the closer skips it), Markdown lists and code fences, JSON and `.env` helpers
- CSV/TSV editor with a table view and a raw text view (`Ctrl+T`) that never alters data it was not asked to change
- PDF text extraction in a read-only tab

## Install

macOS, Linux and WSL (Windows: run it inside WSL). One command, no sudo:

```bash
curl -LsSf https://raw.githubusercontent.com/espinosa012/mufoed-cli/main/install.sh | sh
```

or, from a clone of this repository:

```bash
sh install.sh
```

The installer uses [uv](https://docs.astral.sh/uv/) (it offers to install it if it is missing), which
also downloads Python 3.11+ when your system has an older one. The command lands in `~/.local/bin`,
which is added to your shell `PATH` (skip that with `--no-modify-path`). Then, in a new terminal:

```bash
mufoed-cli ~/notes
mufoed-cli --version
```

Options: `--ref TAG` (install a branch or tag), `--editable` (link your clone, for development),
`--from PATH_OR_URL`, `--yes` (no questions), `--dry-run`, `--help`. Running it again upgrades.
Uninstall with `sh install.sh --uninstall` (your settings in the configuration folder are kept).

On Linux, copy and paste need `wl-clipboard`, `xclip` or `xsel`; on WSL they use Windows'
`clip.exe` / PowerShell. The git features need `git`. The installer warns when any is missing.

## Requirements (development)

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)

## Quick start

From the repository root:

```bash
uv run mufoed-cli
```

or use the wrapper script, which forwards all arguments to the same command:

```bash
bash mufoed-cli.sh
```

`uv` creates the virtual environment and installs dependencies on first run.

> **Breaking change:** `uv run main.py` no longer exists. The code now lives in the `mufoed_cli`
> package under `src/`; use `uv run mufoed-cli` (or `python -m mufoed_cli`) instead.

### Start with a path

```bash
uv run mufoed-cli notes/             # directory: becomes the explorer root
uv run mufoed-cli notes/today.md     # file: opens it (its folder becomes the root)
uv run mufoed-cli notes/new-idea.md  # missing file: it is created and opened
```

`mufoed-cli.sh` runs from the repository directory, so relative paths passed to the script are
resolved against the repository.

### Install the `mufoed-cli` command

To launch the editor from any folder (that folder becomes the explorer root), install the package
as a uv tool. `--editable` keeps it pointing at this checkout, so code changes apply without
reinstalling:

```bash
uv tool install --editable /path/to/mufoed-cli
```

```bash
cd ~/notes && mufoed-cli
```

Reinstall with `--reinstall` after changing dependencies; remove it with `uv tool uninstall mufoed-cli`.
The app never writes its own files into the folder you launch it from: settings, sessions, your
theme and backups live in the configuration folder (see [Configuration](#configuration)).

## Keyboard shortcuts

### Application

| Keys | Action |
|---|---|
| `Ctrl+N` | New untitled file (`untitled-1`, `untitled-2`, …) |
| `Ctrl+S` | Save (asks for a name for untitled files; `.md` is added if there is no extension; asks before overwriting an existing file and refuses a file open in another tab). Saves are atomic: a failed save never leaves a half-written file |
| `Ctrl+Shift+S` / palette → **save as** | Save the current tab under another name or path, pre-filled with its current path. `Ctrl+Shift+S` only reaches the app in terminals with the kitty keyboard protocol (kitty, WezTerm, Ghostty, iTerm2 with CSI u); elsewhere it arrives as `Ctrl+S`, so use the command palette |
| `Ctrl+W` | Close tab (asks to save if there are unsaved changes) |
| `Ctrl+Q` | Quit (asks for every file with unsaved changes) |
| `Ctrl+B` | Show/hide the sidebar |
| `Alt+Tab` (`Option+Tab` on macOS) / palette → **toggle focus** | Move focus between the sidebar and the editor |
| `Ctrl+P` | Command palette (includes **settings**) |
| `Ctrl+PgDown` / `Ctrl+PgUp` | Next / previous tab (wraps around) |
| `Ctrl+1` … `Ctrl+9` | Go to tab by position |
| `Ctrl+O` / palette → **open file** | Quick open: fuzzy-find a file under the explorer root by its path (hidden folders, `__pycache__` and `node_modules` are skipped; hidden files such as `.env` are listed) |
| palette → **open recent** | Reopen one of the last 20 files you used |
| `Ctrl+F` / palette → **find** | Find in the current file (text editor or CSV raw view): a bar opens above the status bar |
| `Ctrl+R` / palette → **replace** | Find and replace (`Ctrl+H` is not used: terminals send it as Backspace) |
| `Ctrl+G` / palette → **go to line** | Go to `line` or `line:column`; in the CSV table, go to a data row |
| `Ctrl+Left` / `Ctrl+Right` (in the sidebar) | Narrow / widen the sidebar by 2 columns (12–60), saved like a mouse resize |
| `F4` / `F7` (in the sidebar) | New file / new folder in the selected folder (missing folders are created; a new file is opened). Also palette → **new file in explorer**, **new folder** |
| `F2` (in the sidebar) | Rename or move the selected file or folder (type a new path relative to the explorer root). Open tabs follow it and keep unsaved changes. Also palette → **rename or move** |
| Type (in the sidebar) | Filter the explorer: only entries whose name contains the text (and their folders) are shown, matches in yellow; the text is shown on the sidebar's top border. `Backspace` edits it, `Esc` restores the tree as it was. Space toggles folders unless a filter is active |
| `Delete` (in the sidebar; `fn+Delete` / ⌦ on a Mac keyboard) | Move the selected file or folder to the system trash, after confirmation (open files with unsaved changes are named; their tabs are closed). If the trash is unavailable you are asked whether to delete permanently. Symlinks are removed, never their target |

While a dialog is open (save prompt, confirmations, settings), app shortcuts are disabled: press `Esc` first. In the filename prompt, `Tab` completes folder names relative to the explorer root (absolute and `~` paths work too); press it again to cycle.

### Text editor

| Keys | Action |
|---|---|
| `Tab` | Indent with 4 spaces (does not move focus) |
| `Ctrl+A` / `Super+A` | Select all |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | Copy / cut / paste with the system clipboard (`Super+C/X/V` on macOS) |
| `Ctrl+D` | Duplicate the selection, or the current line |
| `Shift+Arrows` | Extend the selection |
| `Shift+PgUp` / `Shift+PgDown` | Extend the selection one page up / down. Some terminals (Terminal.app by default) keep these keys for their own scrollback and never send them to the app |
| `Esc` | Clear the selection (the cursor stays where it was). It never moves the focus: use `Alt+Tab` |
| `Alt+Z` (`Option+Z` on macOS) / palette → **toggle word wrap** | Wrap long lines, or stop wrapping them (display only). Markdown and plain text wrap by default; code and the CSV raw view do not |
| `Ctrl+Left/Right`, `Alt+Left/Right` | Move by word |
| `Ctrl+Shift+Left/Right`, `Alt+Shift+Left/Right` | Select by word |
| `Ctrl+Backspace/Delete`, `Alt+Backspace/Delete` | Delete word left / right |

### CSV editor

| Keys | Action |
|---|---|
| `Ctrl+T` (or `Ctrl+,`) / palette → **toggle view** | Toggle table / raw text view (in a Markdown tab: text / rendered preview). `Ctrl+,` only reaches the app in terminals with the kitty keyboard protocol; `Ctrl+T` works everywhere |
| `Alt+P` (`Option+P` on macOS) / palette → **toggle split preview** | Markdown tab: text and live rendered preview side by side |
| Type a character | Start editing the cell, replacing its value (the cell shows what you type followed by `▏`) |
| `F2` | Edit the cell keeping its value |
| `Enter` / `Tab` / `Shift+Tab` | Commit and move down / right / left |
| `Esc` | Cancel the current edit |
| `Backspace` / `Delete` (not editing) | Empty the cell (`Ctrl+Z` restores it) |
| `Home` / `Ctrl+Up` | Select the header cell of the column (highlighted). There, `Left`/`Right` change column, typing or `F2` rename it, `Enter` confirms and goes back to row 1, `Esc` or `Down` go back without changes |
| `Ctrl+Z` / `Ctrl+Y` | Undo / redo cell and header edits and row insertions |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | Copy / cut / paste the cell value |
| `Alt+Enter` / palette → **insert row** | Insert an empty row below |
| `Ctrl+Shift+Left/Right` | Narrow / widen the column (also drag the column border with the mouse); the cursor and the scroll stay where they are |

The raw text view has the same keyboard as the text editor (word movement and selection, `Shift+PgUp/PgDown`, `Esc`, `Ctrl+D`, system clipboard), without auto-pairs. There, `Tab` inserts a real tab character and never moves the focus (use `Alt+Tab`).

### Markdown preview

`Ctrl+T` (or `Ctrl+,`, or **toggle view**) in a Markdown tab toggles between the text and a read-only rendered preview of the current (even unsaved) text; going back keeps the cursor where it was. Saving and closing work from the preview; find, replace and go to line ask you to go back to the text first. Links in the preview never open.

`Alt+P` (`Option+P` on macOS, or **toggle split preview**) shows the text and the rendered preview side by side instead. The preview follows your typing (0.3 s after the last key) and the cursor's height; the focus stays in the editor, so saving, find / replace, go to line and the status bar work as usual. `Alt+P` again, or `Ctrl+T`, goes back to the text alone.

### Find bar

| Keys | Action |
|---|---|
| Type | Select the first match from the cursor (case-insensitive) |
| `Enter` / `F3` | Next match (wraps around) |
| `Shift+Enter` / `Shift+F3` | Previous match (`Shift+Enter` only in terminals with the kitty keyboard protocol) |
| `Alt+C` (`Option+C` on macOS) | Toggle case sensitivity (`Aa` is shown) |
| `Tab` / `Shift+Tab` | Switch between the find and replace fields |
| `Enter` in the replace field | Replace the current match and go to the next one |
| `Alt+A` (`Option+A` on macOS) | Replace all (one `Ctrl+Z` undoes it) |
| `Esc` | Close the bar and go back to the text |

The search is literal text (no regular expressions). `Ctrl+F` no longer deletes the word to the right: use `Ctrl+Delete` / `Alt+Delete`.

### macOS

`Option` works as `Alt`, and the footer says `Option+…`. Terminals send `Option` in one of two ways, and both work:

- With "Use Option as Meta key" (Terminal.app) or "Esc+" (iTerm2), or with the kitty keyboard protocol, `Option+P` arrives as `Alt+P`.
- By default, `Option+letter` types a character. The app takes `π` (`Option+P`), `Ω` (`Option+Z`) and, in the find bar, `ç` / `©` (`Option+C`) and `å` (`Option+A`) as those shortcuts. These are the characters of the US, ABC, British, Spanish, Latin American and Portuguese layouts.

  So on macOS those characters no longer type in the editor (or in the find bar). To get one back, give its shortcut only its `alt+` key in `config.json`, e.g. `"keybindings": {"toggle_split_preview": "alt+p"}` frees `π`.

Some shortcuts depend on the terminal:

- `Option+Tab` and `Option+Enter` only reach the app with the kitty keyboard protocol (Ghostty, kitty, WezTerm, iTerm2 with CSI u). Elsewhere they arrive as plain `Tab` / `Enter`; use **toggle focus** / **insert row** in the palette.
- `Ctrl+,` needs that protocol too; use `Ctrl+T`.
- With Option as Meta, `Option+Backspace` arrives as `Ctrl+W` and closes the tab (you are still asked about unsaved changes). Leaving Option as Meta off avoids it.

### Status bar

The bar above the shortcut footer follows the active tab:

- Text files: `Ln 12, Col 5 | Markdown`, plus `| 4 selected` (characters) when there is a selection. Unknown languages show `Plain text`.
- CSV table: `Rows: 50 | Row: 4 | <preview of the row>`.
- CSV raw text view: `Ln 1, Col 1 | CSV`.
- No open tabs: empty.

### Git

When the explorer root is inside a git repository, changed files get a mark after their name: `M` modified, `A` added, `?` untracked, `U` conflicted, `R` renamed; folders that contain changes get `•`. Marks are refreshed every 5 seconds and after saving, creating, moving or deleting from the app. Command palette → **git diff** compares the current file with `HEAD` side by side (see below), unsaved changes included.

#### History and side-by-side diff

Command palette → **git log** opens the repository's history full screen, in the spirit of JetBrains' Git Log:

- one row per commit, newest first (up to 1000): git's branch graph with its colours, branches / tags / `HEAD` before the subject, the author, the date and the short hash. Merges are shown in italics, and pull requests found in the messages (`Merge pull request #12 …`, squashed `… (#12)`) get a `PR #12` label;
- type to filter (`/` jumps to the filter) by message, author, hash, branch, tag or `PR #N`; `b` switches between every branch and the current one; `m` shows only merges and PRs;
- the right panel shows the selected commit (full hash, author and email, committer, parents, refs, whole message) and the files it changed (`M A D R`). A first **Local changes** row lists the uncommitted files;
- Enter on a commit moves to its files, Enter on a file opens the diff, Tab moves between filter, table and files, Esc closes.

**git log (current file)** shows the same screen with only the commits that touched the current file (following renames).

The diff viewer shows the old version on the left and the new one on the right, line numbers on both sides, aligned with gaps where a side has no line: deleted lines in red, added in green, modified in cyan with the changed characters stronger (colours from the theme palette). `n` / `F7` and `p` / `Shift+F7` jump to the next / previous change (the header shows `change i/N`), arrows and PgUp/PgDn scroll both sides together, ←/→ scroll sideways, Esc goes back. Binary files show `Binary file`.

The status bar ends with the current branch and how far it is from its upstream, e.g. `git: main ↑2 ↓1` (`↑` commits to push, `↓` commits to pull, as of the last fetch; `git: (a1b2c3d)` when detached). Command palette → **git changes** lists every changed file with its mark (`M notas/plan.md`); type to filter, Enter opens it.

Git operations, also from the command palette, act on the repository of the explorer root:

- **git commit** asks for a message and commits every change (`git add -A`). If a tab has unsaved changes it asks first, since git only sees what is saved.
- **git push** / **git pull** run in the background and report the result or git's error. Pull is fast-forward only; open tabs then follow the disk. They never prompt for credentials: configure a credential helper or SSH key.
- **git discard changes** puts the current file back to its `HEAD` version (after confirming).
- **git file history** lists the commits that touched the current file (following renames); choosing one and confirming writes that version to disk as an uncommitted change. `HEAD` and the branch never move.

### Files changed on disk

Every 2 seconds mufoed-cli checks whether open files were changed by another program. A tab without unsaved changes is reloaded (the cursor stays where it was); a tab with unsaved changes asks whether to reload and lose them. If a file is deleted on disk you are told once and the tab stays open: saving recreates it.

### Backups and recovery

Every 5 seconds the text of each tab with unsaved changes (untitled tabs too, read-only ones not) is copied to `backups/` in the configuration folder, next to `config.json`. The original file is never written. A tab's backup goes away when it is saved or closed, and a normal quit (`Ctrl+Q`) removes them all, so backups only remain after a crash, a closed terminal or a killed process. On the next start the app offers to recover them: each document opens with the recovered text as an unsaved change (in text, undo goes back to the version on disk); answering No discards them. Backups of another instance that is still running are never offered; those of a crashed one are offered whichever folder you start the app in.

## File types

| File | Behavior |
|---|---|
| `.md` | Markdown highlighting; `Enter` continues lists (`-`, `*`, `+`, `1.`, `1)`) and exits on an empty item; typing a third backtick expands a code fence |
| `.json` | `{`/`[` expand into indented blocks, key quotes insert `: `, `Enter` adds a trailing comma |
| `.env`, `.env.*`, `*.env` | Env highlighting; `Space`/`Enter` after a bare key inserts `=` |
| `.csv`, `.tsv` | Table view and raw view. The delimiter (`,` `;` `\|` or tab) is detected per file (`.tsv` is always tab) and kept when saving; quoted values, multi-line cells, ragged rows, line endings and the final newline are preserved, and saving an unchanged file leaves it byte-for-byte identical. Column colors come from the theme; column widths are remembered per file |
| `.pdf` | Read-only extracted text with `--- Page N ---` markers; encrypted PDFs show an error dialog. The text is extracted in the background (`Reading doc.pdf…`): you can keep working and the tab opens when it is ready |
| Others | Highlighting by extension (`.py`, `.toml`, `.yaml`, `.html`, `.css`, `.js`, `.ts`, `.sh`, `.sql`) or plain text |

Text and CSV files larger than 2 MB ask before opening (`big.md is 5.0 MB and may take a few seconds to open. Open it?`): showing them takes about a second per 3 MB of text, and a large CSV table longer. Restoring the session, reloading a file changed on disk and recovering backups never ask.

## Configuration

Settings are stored in `config.json` in the configuration folder, the same wherever you launch the
app from:

1. `$MUFOED_CLI_CONFIG_DIR`, if set;
2. otherwise `$XDG_CONFIG_HOME/mufoed-cli`, if `XDG_CONFIG_HOME` is set to an absolute path;
3. otherwise `~/.config/mufoed-cli` (on macOS too).

The folder and the file are created the first time a setting is saved. Your `theme.json` and the
`backups/` folder live there as well. A `config.json` or `theme.json` in the working directory is
ignored. Several instances (in different folders) share the file: each save re-reads it and changes
only its own setting, so one instance never wipes another's session.

> **Moving from an older version:** earlier versions kept `config.json` and `theme.json` in the
> working directory (the repository, with `mufoed-cli.sh`). They are not imported automatically;
> move them once and delete the old `.mufoed-cli-backups/` folder:
>
> ```bash
> mkdir -p ~/.config/mufoed-cli
> mv /path/to/mufoed-cli/config.json /path/to/mufoed-cli/theme.json ~/.config/mufoed-cli/
> ```

- `csv.delimiter`: default CSV delimiter, used for new files and when a file's delimiter cannot be
  detected (single column, empty file). Change it from the command palette → **settings**; type `\t`
  for a tab. Files that are already open keep their own delimiter.
- `sidebar_width`: sidebar width (12–60), saved when you resize it with the mouse
- `csv.column_widths`: column widths per CSV file
- `sessions`: per root folder, the files open when you quit with `Ctrl+Q` (order, active tab, text cursor). Starting without a file argument reopens them (files that no longer exist are skipped); starting with a file opens only that file. Untitled tabs are not saved.
- `recent_files`: the last 20 files opened or saved under a new name; command palette → **open recent**
- `autosave_seconds`: autosave interval (default 0 = off; at least 2). Named, modified, writable tabs are saved quietly; a file changed on disk by another program is never overwritten (you are asked about it instead).
- `keybindings`: remap shortcuts by id, e.g. `{"find": "ctrl+k", "save_file": "ctrl+s,f8"}` (restart to apply). Ids: `quit`, `save_file`, `save_as`, `close_tab`, `toggle_sidebar`, `new_file`, `toggle_focus`, `open_command_palette`, `select_all`, `undo`, `redo`, `toggle_view`, `toggle_split_preview`, `quick_open`, `find`, `replace`, `go_to_line`, `next_tab`, `previous_tab`, `select_tab_1` … `select_tab_9`, and in the editor `duplicate_selection_or_line`, `toggle_word_wrap`. On macOS, remapping `toggle_split_preview` or `toggle_word_wrap` also drops the `Option` character they accept (see macOS above). Unknown ids or malformed keys are ignored with a notice; a key that clashes with another shortcut wins (you are told once); a key the editor, CSV table or explorer already uses keeps its meaning there (you are told at startup). Keys your terminal does not send (e.g. `ctrl+shift+…` without the kitty protocol) cannot be used.

## Theme

Colors come from a bundled theme in [`src/mufoed_cli/theme/themes/`](src/mufoed_cli/theme/themes/),
merged over a built-in Dracula-inspired default. To customize them, put a `theme.json` in the configuration
folder (next to `config.json`, see [Configuration](#configuration)): it is merged over the bundled theme, so it only needs the keys you
change. Command palette → **edit theme** opens it (creating it with the current palette if it does not
exist). Changes apply after restarting the app.

### Bundled themes

| Theme | Look |
|---|---|
| `dracula` (default) | Dracula: dark purple-grey background, pink, purple, green, yellow and cyan accents |
| `harbor` | Navy `#002b5b` background, slate `#2d4059` panels, orange `#f07b3f` and coral `#ea5455` accents, cream `#f9f5eb` text; cyan `#5fc4d9`, green `#8fd694`, purple `#b9a2e8` and yellow `#f6c85f` complete it |

Choose one with `base` in your `theme.json` (anything else in the file still applies on top), or with
command palette → **select theme**, which writes it for you:

```json
{ "base": "harbor" }
```

An unknown `base` falls back to `dracula`. A `palette` in your `theme.json` overrides the bundled
theme's colours, so after **edit theme** (which copies the whole palette) remove the colours you did
not change before switching themes; **select theme** warns you about it.

### Palette

Every color is a named entry of the `palette` section, a `#rrggbb` value. Styles refer to it with
`$name`, so changing one hex changes every place that uses that color: the editor's syntax
highlighting and its background, text, gutter, cursor, current line and selection, the CSV colors,
the explorer's git marks and filter highlight, and the rest of the interface (sidebar, tabs, footer,
status bar and dialogs). The defaults are Dracula's:

`background`, `surface`, `panel`, `current_line`, `selection`, `foreground`, `comment`, `cyan`,
`green`, `orange`, `pink`, `purple`, `red`, `yellow`.

```json
{
  "palette": {
    "background": "#1e1e2e",
    "pink": "#f38ba8"
  }
}
```

You can add your own names (`"teal": "#008080"`) and use them in any style (`"bold $teal"`).

The interface is the Textual theme `mufoed-cli`, built from the palette. The optional `ui` section
chooses the color of each of its roles, as a `$name` or a `#rrggbb`: `primary` (`$purple`),
`secondary` (`$comment`), `accent` (`$pink`), `warning` (`$orange`), `error` (`$red`), `success`
(`$green`), `foreground`, `background`, `surface` and `panel` (their palette namesakes). With the
defaults it looks like Textual's built-in `dracula` theme.

```json
{ "ui": { "accent": "$cyan" } }
```

### Syntax styles

Sections: `common`, `markdown`, `json`, `python`, `shell` (`.sh`), `env` and `csv`. Each editor uses
`common` plus the section of its language, so a token set in `json` only affects JSON files; other
languages (TOML, YAML…) use `common` only. A flat legacy format (no sections) is also accepted.

Styles are space-separated words: modifiers (`bold`, `italic`, `underline`, `strike`, `dim`), a
color (`$name` from the palette, `#rrggbb` or a name) and `on <color>` for the background.
Headings use `heading1`…`heading6` (aliases: `h1`…`h6`, `heading_1`…`heading_6`), each with a
`.marker` variant. `csv.column_colors` is a list of colors that repeats when there are more columns
than colors.

```json
{
  "markdown": {
    "heading1": "bold $pink",
    "heading2": "bold #ffb86c"
  },
  "csv": {
    "column_colors": ["$cyan", "$green", "#ffb86c"]
  }
}
```

A missing or invalid file is ignored. An invalid style (for example an unknown color or a `$name`
that is not in the palette) is ignored too: that token keeps its previous value and the app still
starts. A palette color that is not `#rrggbb`, or an invalid `ui` role, keeps its previous value.

## Development

```bash
uv sync                          # create .venv with runtime and dev dependencies
uv run pytest                    # tests (Textual run_test harness, pytest-asyncio)
uv run ruff check                # lint
uv run ruff format               # format
uv run pyright                   # type-check
uv run pre-commit install        # run ruff and pyright on every commit
```

CI (GitHub Actions) runs lint, format check, pyright and tests on Python 3.11, 3.12 and 3.13.

Changes follow a spec-driven workflow with [OpenSpec](https://github.com/Fission-AI/OpenSpec):
specs live in [`openspec/specs/`](openspec/specs/) and in-flight changes in
[`openspec/changes/`](openspec/changes/).

## Project structure

```
src/mufoed_cli/
├── app.py            # MufoedCliApp: layout, bindings, file/tab/quit flows, entry point
├── editor.py         # EditorTextArea: text editor with language assistants
├── editors/
│   ├── csv_document.py # CsvDocument: CSV text model, parse/serialize, delimiter detection
│   └── csv_editor.py # CsvEditor (table + raw views), CsvGrid, CsvRawEditor
├── editing/          # key constants, language detection, text utils, assistants/
├── managers/         # ConfigManager, FileManager, TabManager
├── theme/            # theme.json, loader, parser, builder, defaults, aliases
└── ui/               # modals/, widgets/, command palette providers, status bar text
tests/                # pytest suite
openspec/             # specs and changes (spec-driven development)
docs/history/         # notes from earlier refactors
```
