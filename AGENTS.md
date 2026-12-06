# mufoed-cli — agent notes

## Project shape
All code lives in the `mufoed_cli` package under `src/` (absolute imports: `from mufoed_cli.x import ...`).
- `src/mufoed_cli/app.py`: `MufoedCliApp(App)` — app orchestration, bindings, modals, sidebar/tab management; `main()` is the `mufoed-cli` entry point (`python -m mufoed_cli` also works)
- `src/mufoed_cli/documents.py`: `EditableDocument` protocol (what the app needs from an editor: `file_path`, `display_name`, `dirty`, `is_read_only`, `write_newline`, `text_to_save()`, `saved_as(path)`) and the messages editors post: `DocumentStateChanged`, `CloseRequested`, `ColumnWidthsChanged`.
- `src/mufoed_cli/editor.py`: `EditorTextArea` (main text editor with language assistants)
- `src/mufoed_cli/editors/csv_document.py`: `CsvDocument` — pure-Python CSV model (no Textual): the document **text** is the source of truth and is what gets saved; rows are parsed from it with the `csv` module. Also `parse`/`serialize`/`detect_delimiter`/`detect_newline`.
- `src/mufoed_cli/editors/csv_editor.py`: `CsvEditor(Container)` — grid + raw views over one `CsvDocument`, `CsvGrid(DataTable)`, `CsvRawEditor(TextArea)`
- `src/mufoed_cli/managers/`: `ConfigManager`, `FileManager`, `TabManager`, `paths` (the user's configuration folder: `config_dir()` = `$MUFOED_CLI_CONFIG_DIR` → absolute `$XDG_CONFIG_HOME/mufoed-cli` → `~/.config/mufoed-cli`, read on every call; `config_file()`, `user_theme_file()`, `backup_dir()`, `ensure_parent()`; never the cwd), `atomic_write.atomic_write_text` (the **only** way files and `config.json` are written: temp file + `os.replace`, keeps permissions, writes through symlinks)
- `src/mufoed_cli/editing/`: key constants (`keys.py`), pure plain-text search (`search.py`: `find_matches`, `replace_all`, `parse_goto`), shared text keyboard (`text_keys.py` `KeyboardTextArea`), **language registry** (`languages.py`), language detection facade, text utils (`TextUtils.typed_char` is the only key→character extractor), assistants under `assistants/`
- `src/mufoed_cli/theme/`: `themes/<name>.json` (bundled themes: `dracula` default, `harbor`), parser, loader, builder, defaults, aliases — plus `theme_manager.py` backward-compat shim
- `src/mufoed_cli/ui/`: modals (`ui/modals/`), widgets (`ui/widgets/`), command palette providers (`EditorCommandProvider`: find / replace / go to line, toggle view / focus, insert row…), `status.py` (status bar text)
- Packaging: setuptools with `packages.find where = ["src"]`; `theme/themes/*.json` is package data.

## Run, test, lint
- Python ≥ 3.11 (pinned to 3.11 locally via `.python-version`), environment managed by `uv`.
- Launch: `uv run mufoed-cli [path]` or `bash mufoed-cli.sh [path]` (the script cds into the repo first).
- Installer: `install.sh` (POSIX `sh`, not bash: `curl | sh` may run `dash`) → `uv tool install --force --python ">=3.11"` from the checkout next to it, else the GitHub `archive/<ref>.tar.gz`; platform from `uname -s` (+ WSL env / `/proc/version`); questions read `/dev/tty`. `tests/test_installer.py` runs it with fake `uv` / `uname` in a minimal `PATH`. `mufoed-cli --version` / `--help` are handled in `main(argv)` before building the app.
- Tests: `uv run pytest` (single file: `uv run pytest tests/test_editor.py -v`).
- Lint / format: `uv run ruff check`, `uv run ruff format`.
- Types: `uv run pyright` (basic mode, must report 0 errors).
- All hooks: `uv run pre-commit run --all-files`. CI runs ruff, pyright and pytest on 3.11–3.13.
- Everything above must pass before committing.

## Spec-driven workflow (OpenSpec)
- Specs (current behavior contracts) live in `openspec/specs/<capability>/spec.md`; changes in `openspec/changes/<name>/` (proposal, design, delta specs, tasks). Artifacts are written in Spanish; code, identifiers and docstrings in English.
- New behavior or behavior fixes start with a change proposal (`/opsx:propose`), are implemented with `/opsx:apply` and archived with `/opsx:archive`.
- Starting analysis and roadmap: `notes/analisis-2026-11-27.md`.

## Widgets ↔ app (easy to regress)
- Widgets never access `MufoedCliApp` attributes (`hasattr(self.app, ...)` is gone). They implement `EditableDocument` and **post messages**; the app handles `on_document_state_changed`, `on_close_requested`, `on_column_widths_changed`, `on_ascii_directory_tree_delete_requested`, `on_ascii_directory_tree_width_changed`.
- `AsciiDirectoryTree` gets its initial width via `width=`; `Ctrl+Left/Right` and mouse drags resize it using `outer_size.width` (it includes the border, like `styles.width`) and post `WidthChanged`; the settings command uses `app.run_action("open_settings")`.
- `FileManager.save_document(document, path)` saves any `EditableDocument` (atomic write with `document.write_newline`, then `document.saved_as(path)`); `file_manager.py` must not import widgets (a test checks it).
- Every widget must work in a bare `App` (see `tests/test_documents.py`).

## Testing
- Test files: `test_main.py` (also `--version` / `--help`), `test_installer.py` (install.sh with fake `uv` / `uname`), `test_editor.py`, `test_csv_editor.py`, `test_theme_manager.py`, `test_package.py` (every module imports, theme is packaged), `test_csv_document.py` (model + hypothesis round-trip properties), `test_csv_integrity.py` (csv-data-integrity spec scenarios), `test_isolation.py`, `test_config_paths.py` (configuration folder resolution), `test_user_config_dir.py` (config / theme in the configuration folder, instances sharing `config.json`, working folder left unchanged), `test_atomic_write.py`, `test_safe_file_operations.py`, `test_documents.py` (contract + messages in bare apps), `test_modal_screens.py`, `test_scoped_themes.py` (theme scopes, layers, invalid values), `test_theme_palette.py` (palette, `$name`, editor base colours, `mufoed-cli` UI theme = `dracula` by default, explorer colours, "edit theme"), `test_theme_presets.py` (bundled themes, `base`, "select theme"), `test_large_files.py` (2 MB question, PDF in a thread with a blocked fake extraction), `test_editor_keyboard_ux.py` (Escape, Shift+PgUp/PgDn, status bar, language labels), `test_csv_grid_ux.py` (header editing, visible edit, Backspace, widths in place, raw view keyboard), `test_find_replace.py` (search engine, `FindBar` in a bare app, go-to-line, app flows, bottom layout), `test_quick_open.py` (file listing, Ctrl+O palette), `test_sidebar_filter.py` (type-to-filter, restore), `test_markdown_preview.py` (Ctrl+, preview, long-file speed), `test_markdown_split.py` (Alt+P live split), `test_session.py` (session per root, recent files), `test_explorer_operations.py` (new file/folder, rename/move), `test_word_wrap.py` (Alt+Z, defaults), `test_external_changes.py` (reload / ask / deleted on disk), `test_shortcuts_config.py` (config.json keybindings), `test_sidebar_width.py` (Ctrl+Left/Right), `test_autosave.py`, `test_backups.py` (backup manager with dead / alive pids, backups while editing, recovery), `test_git_status.py` (real repos in tmp_path; skipped without git), `test_git_branch.py` (branch in the status bar, "git changes"), `test_git_operations.py` (commit / push / pull with a bare remote in tmp_path, discard, file history), `test_macos_shortcuts.py` (Option characters with `keys.is_macos` patched, footer labels, Ctrl+T, palette alternatives).
- `tests/conftest.py` has an autouse fixture that chdirs into `tmp_path` and sets `MUFOED_CLI_CONFIG_DIR` to the same `tmp_path` (and unsets `XDG_CONFIG_HOME`): tests must never read or write files in the repository or the real `~/.config/mufoed-cli`. Tests that check the working folder stays clean point `MUFOED_CLI_CONFIG_DIR` somewhere else.
- Apps created with `app = MufoedCliApp()` + `async with app.run_test() as pilot:`. Use `await pilot.pause()` to let async events settle. `asyncio_mode = "auto"` is configured.
- `test_editor.py` uses `_EditorHarnessApp(App)` helper for isolated editor tests.
- Answer dialogs in tests with the `conftest.py` helpers (`answer_filename`, `answer_settings`, `modal_result`, `settle`) or real key presses / clicks, never by poking callbacks.
- Never use the real system trash: `conftest.py` makes `send2trash.send2trash` fail; deletion tests replace `FileManager.trash`.
- Mock `pyperclip` and file I/O when appropriate; `monkeypatch.setattr` targets use full module paths (`"mufoed_cli.managers.file_manager.pdfplumber"`). Test both success and error paths.
- Pyright relaxes `reportOptionalMemberAccess` / `reportAttributeAccessIssue` for `tests/` only.

## Typing suppressions
- `src/` has **no** `pyright: ignore` today. A new one is allowed only with a preceding `# TODO(<openspec-change>): ...` comment naming the change that removes it. No private Textual imports (`textual.*._*`).

## Shortcuts (from code)
- App-level (Ctrl on all OSes): `Ctrl+Q/S/W/B/N`, `Ctrl+P` (command palette), `Ctrl+O` (quick open), `Ctrl+F/R/G` (find, replace, go to line), `Ctrl+T` / `Ctrl+,` (CSV toggle / Markdown preview; `Ctrl+,` only arrives with the kitty keyboard protocol, `Ctrl+T` everywhere), `Alt+P` (Markdown split preview, `priority=True`), `Ctrl+PgDown/PgUp` (next/prev tab), `Ctrl+1..9` (select tab).
- Editor-level (in `EditorTextArea.BINDINGS`): `Ctrl+D` (duplicate), `Ctrl+A/Z/Y`, `Super+C/X/V` (macOS clipboard), `Ctrl/Alt+Backspace/Delete` (word delete), `Ctrl/Alt+Left/Right` (word nav), `Ctrl/Alt+Shift+Left/Right` (word select).
- Toggle focus: `Alt+Tab` (palette "toggle focus": many terminals never send it). `Escape` in `EditorTextArea` only clears the selection (intercepted in `_on_key` before the assistants, also read-only): it never moves the focus, unlike Textual's indent mode.
- `Shift+PgUp/PgDn` select by pages: `action_cursor_page_up/down(select=False)` copy Textual's logic with `move_cursor(..., select=select)`.
- Word wrap: `LanguageSupport.soft_wrap` (markdown, `PLAIN_TEXT`) sets `EditorTextArea.soft_wrap` at creation only (later language changes keep the user's choice); `CsvRawEditor.soft_wrap = False` (Textual's default is True); `Alt+Z` → `KeyboardTextArea.action_toggle_word_wrap`.
- The shared text keyboard (bindings, `pyperclip` clipboard, duplicate, pages, Escape, close tab) lives in `editing/text_keys.py` `KeyboardTextArea`; `EditorTextArea` (adds language, assistants, pairs, document) and `CsvRawEditor` (`tab_behavior="indent"`, `indent_type="tabs"`: Tab inserts `\t`) both inherit it. `text_keys.py` must not import app widgets (a test checks it).
- `Tab` in EditorTextArea: 4-space indent (not widget focus change). In CsvGrid: `Tab`/`Shift+Tab` commit and move right/left (no wrap-around).

## Git
- `managers/git.py` (no Textual): `run_git` (subprocess, 5 s timeout, None on any failure), `repo_root`, `parse_status` / `status` (porcelain v1 -z → absolute path → `M A ? U R`; deletions skipped), `diff` (tracked: `diff HEAD`; untracked: `--no-index /dev/null`).
- The app finds the repo once on mount; `refresh_git_status()` (thread worker, group `git`, exclusive) runs on mount, every `GIT_REFRESH_SECONDS`, after saves and in `_refresh_sidebar`, and hands the marks to `AsciiDirectoryTree.set_git_status` (folders with changes get `•`, shown by `render_label`). Palette "git diff" → `DiffModal(title, text)`.
- Branch: `git.branch_info` (`status --porcelain=v2 --branch`, `parse_branch` → `BranchInfo(name | None, commit | None, ahead, behind)`) is read by the same `refresh_git_status` worker; `_show_git_status(marks, branch)` stores `_git_branch` and `_refresh_status` appends `ui/status.py` `branch_status(info)` (`git: main ↑2 ↓1`), also with no tabs. Palette "git changes" → `git_changes_provider(entries, repo)` (existing files only) → `OpenFileRequested`.
- Operations: `git.run(args, cwd, timeout=)` → `GitResult(ok, output, error)` (bytes decoded strictly, so CRLF survives; `stdin=DEVNULL`, `GIT_TERMINAL_PROMPT=0`); `commit_all`, `push` / `pull` (`--ff-only`, `REMOTE_TIMEOUT_SECONDS`), `discard`, `file_log` (`--follow`, `FileVersion.path` is the path in that commit), `show_version`. `run_git` wraps `run`.
- App: "git commit" → `_commit_flow` (Nothing to commit / confirm unsaved tabs / `TextPromptModal`); push / pull → thread worker group `git-remote`, pull then `check_disk_changes()`; "git discard changes" and "git file history" (`file_history_provider` → `RestoreVersionRequested` → `_restore_flow`) confirm, write the disk and `_reload_tab`. HEAD never moves.

## Autosave
- `config.json` `autosave_seconds` (0 = off, min 2) → `set_interval(..., autosave)`. `autosave()` (public; tests call it) skips dialogs, untitled, clean, read-only tabs and files whose disk signature differs from `_disk_signatures` (external changes win), then `_save_content(..., quiet=True)`.

## Backups and recovery
- `managers/backup_manager.py` (no Textual): `BackupManager(folder=paths.backup_dir(), pid=)` (`backups/` in the configuration folder, never the cwd) writes `<pid>-<key>.json` (`path`, `name`, `text`, `pid`) with `atomic_write_text`; `orphans()` = other pids that are not alive (`pid_alive`: `os.kill(pid, 0)`); `clear()` only touches its own pid.
- App: `set_interval(BACKUP_SECONDS, backup_unsaved)`; `backup_unsaved()` (public) keys documents by `id(document)`, writes only when the text hash changes and removes keys no longer dirty/open. `_exit_cleanly()` clears before `exit()` (both quit paths). `on_mount` runs `_recover_backups(session_worker)` (waits for the session restore): `ConfirmModal`, then `_recover` (text: `_build_editor` + `editor.replace` after mount, so undo gives the disk version; CSV: `_create_csv_editor(path, text)`; open path → `replace_editor`; missing path / untitled → new `EditorTextArea`), then discards the orphans.

## macOS Option key
- Without "Option as Meta", Option+<letter> arrives as the character it types (`π`, `Ω`, `ç`/`©`, `å`). `editing/keys.py`: `is_macos()` (read on every call; tests patch `keys.is_macos`), `MACOS_OPTION_CHARACTERS`, `OPTION_SHORTCUTS` (binding id → `alt+<letter>`), `platform_keymap()` (`{}` outside macOS), `option_character_keys()`, `shortcut_label()`.
- `_apply_keymap` calls `set_keymap({**platform_keymap(), **user})`: a user remap drops the Option character. The bindings it extends must have an `id` and be `priority=True` (else the focused `TextArea` / `Input` inserts the character first): `toggle_split_preview`, `toggle_word_wrap`, `FindBar`'s `find_toggle_case` / `find_replace_all`.
- Textual drops ancestor bindings for keys the focused widget consumes (`check_consume_key`): `KeyboardTextArea` and `FindInput` return False for `option_character_keys()`.
- Footer labels: `MufoedCliApp.get_key_display` (Textual hook) → `shortcut_label` (`Alt+` → `Option+` on macOS).

## Configurable shortcuts
- `MufoedCliApp.BINDINGS` are rebuilt with `id=<action>`; `EDITOR_SHORTCUT_IDS` (text_keys) adds `duplicate_selection_or_line` / `toggle_word_wrap`. `configurable_shortcuts()` lists them. `on_mount` → `_apply_keymap()`: validates `ConfigManager.keybindings`, calls Textual's `set_keymap`, warns about ignored ids and about keys already bound by the editor / CSV / explorer (focused widgets beat non-priority app bindings). `handle_bindings_clash` reports a clash once. A new app binding needs no extra work (it gets its id), but update the README id list.

## Changes on disk
- `MufoedCliApp._disk_signatures[path] = FileManager.disk_signature(path)` (`(mtime_ns, size)` or None), recorded on open, restore, save and move. `set_interval(DISK_CHECK_SECONDS, check_disk_changes)`; `check_disk_changes()` is public (tests call it directly), skips while a dialog is open, reloads clean tabs (`_reload_tab` → `TabManager.replace_editor`, same tab and tracked path, cursor restored), asks with `ConfirmModal` for dirty ones, warns once for deleted files.

## Session and recent files
- `config.json` `sessions[<root>] = {"files": [{"path", "cursor": [row, col] | null}], "active"}` and `recent_files` (max 20), validated on load (`ConfigManager.session_for` / `set_session` / `recent_files` / `add_recent_file`).
- `action_quit` takes `_session_snapshot()` *before* `_quit_flow` closes tabs and writes it right before `exit()` (never on cancel). `on_mount` without a startup file runs `_restore_session()`, which opens tabs one by one with `TabManager.add_tab_async` (deterministic order; cursor set after mount) using `_build_editor` (shared with `_open_file_in_tab`).
- Recents are recorded in `_open_file_in_tab` and on save-as; palette "open recent" → `recent_files_provider(paths, root)`.

## Markdown preview
- `MufoedCliApp.action_toggle_view` (Ctrl+, / Ctrl+T, palette "toggle view"; `toggle_csv_view` kept as an alias): `CsvEditor` → its own toggle; markdown `EditorTextArea` → mounts `ui/widgets/markdown_preview.py` `MarkdownPreview(text)` in the pane and hides the editor (`display = False`), or removes it. The editor stays the pane's document, so save/close/dirty are unchanged.
- `EditorTabPane.preview` / `previewing` / `focus_content()` (focus the preview or the editor: use it instead of `pane.editor.focus()`). While previewing: status `Preview | Markdown`, find / replace / go to line only warn.
- `MarkdownPreview` is a `VerticalScroll` with **one** `Static` holding `rich.markdown.Markdown(text, hyperlinks=False)` (links show as `text (url)`, nothing clickable); `rendered_text()` returns the painted lines for tests. Don't go back to Textual's `Markdown` / `MarkdownViewer`: they mount a widget per block / list item (~500 for `AGENTS.md`, seconds to open) and `MarkdownViewer` navigates on link clicks even with `open_links=False`. `test_long_markdown_*` guard the speed.
- Split view (`Alt+P`, `action_toggle_split_preview`): `pane.split = True` + class `-split` (app CSS: horizontal layout, both `1fr`); `previewing` is False while split (the editor is visible and focused, so find / status work). `on_text_area_changed` debounces `preview.update_text` with `pane.split_timer` (`SPLIT_REFRESH_SECONDS`); `on_text_area_selection_changed` → `scroll_to_fraction`. `Ctrl+,` while split closes it; `TabManager.replace_editor` keeps the split (new editor mounted before the preview).

## Explorer operations
- `AsciiDirectoryTree` `F2` / `F4` / `F7` post `RenameRequested(path)` / `CreateRequested(folder, is_dir=)` (non-printable keys: typing filters). `selected_path()` / `selected_folder()` are public; palette commands use them.
- The app prompts with `FilenamePromptModal(title=, hint=)`, resolves answers against the root (`_explorer_path`, no symlink resolution), refuses existing targets, moving a folder inside itself and the root, then calls `FileManager.create_file` / `create_folder` / `move` (EXDEV → `shutil.move`). `TabManager.move_open_paths(source, target)` re-keys open tabs, sets `file_path` (not `saved_as`: dirty state is kept) and the language.

## Sidebar filter
- `AsciiDirectoryTree` filters itself: printable keys (space only once filtering) edit `filter_text`; `_show_filter` rebuilds the root's children from `FileManager.list_project_files(root, include_dirs=True)` with `DirEntry(path, loaded=True)` nodes (so DirectoryTree never loads them from disk), ancestors expanded, matches styled `MATCH_STYLE`, title on the top border (`-filtering` class).
- `clear_filter()` rebuilds a skeleton of the folders expanded before filtering and calls `reload_node(root)` (public reload reopens them from disk), then moves the cursor to the filtered selection or its nearest visible parent. `reload()` while filtering recomputes the filter instead of dropping it (the app calls it after saves and deletions).

## Quick open
- `Ctrl+O` (`action_quick_open`) pushes Textual's `CommandPalette(providers=[file_open_provider(root)])`. `file_open_provider(root)` builds a `FileOpenProvider` subclass bound to the explorer root (Textual instantiates providers by class), listing `FileManager.list_project_files(root)` in a thread. Choosing a hit posts `OpenFileRequested(path)`; `on_open_file_requested` calls `_open_file_in_tab`.
- `list_project_files`: `os.walk(followlinks=False)`, prunes hidden folders + `SKIPPED_DIRS`, keeps hidden files, sorted by relative path (case-insensitive), `PROJECT_FILES_LIMIT`.

## Find / replace / go to line
- `ui/widgets/find_bar.py` `FindBar`: opened by the app with `open(target_text_area, replace=)`; it searches and replaces on that `TextArea` only (no app access, works in a bare `App`). App bindings `ctrl+f` / `ctrl+r` / `ctrl+g` are `priority=True` (they beat `TextArea`'s `ctrl+f` = delete word). `ctrl+h` is unusable (arrives as `backspace`).
- `MufoedCliApp._search_target()`: the editor, or a `CsvEditor`'s `raw_editor`; the CSV table only gets a hint. The bar closes on tab activation and when focus moves to another widget inside `#main-tabs` (e.g. CSV view toggle).
- `ui/modals/goto_line_modal.py` `GotoLineModal(max_line, noun=)` dismisses with `(line, column | None)` (1-based) or None; text → `cursor_location`, CSV table → `cursor_coordinate` row.
- Bottom layout (easy to regress, B22): `#workspace` (`height: 1fr`), then `FindBar` and `#status-bar` in the normal flow, then the docked `Footer`. Never `dock: bottom` the status bar: docked widgets on the same edge overlap and the Footer hides it.

## Status bar
- `ui/status.py` builds the text as pure functions (`text_status`, `csv_grid_status`, `status_for(content)`); `MufoedCliApp._refresh_status()` writes it. The app refreshes on `TextArea.SelectionChanged`, `DataTable.CellHighlighted`, `CsvGrid.HeaderHighlighted` and `DescendantFocus` (only when the sender is in the active tab), on tab activation, `TabbedContent.Cleared` and `DocumentStateChanged`. Widgets don't know about the bar.
- `CsvEditor.current_view` / `grid` / `raw_editor` are the public read-only views (the app never reads `_grid` / `_current_view`).

## File-type flows
- `.csv`, `.tsv` → `CsvEditor` (grid + raw toggle via `Ctrl+T` / `Ctrl+,`; palette "insert row" = `Alt+Enter`), built from `FileManager.read_csv` (reads with `newline=""`). Delimiter detected per file (Sniffer validated against the header → header counting → `config.json` `csv.delimiter` as default; `.tsv` = tab) and fixed while the file is open; the settings modal only changes the default (accepts `\t`).
- `CsvGrid` header: `header_column` (None in the data rows) is the selected header cell; `Home`/`Ctrl+Up` select it, `show_cursor` is off meanwhile, `on_key` handles it first (`_on_header_key`) and `CsvGrid.HeaderHighlighted` is posted on every change. Edits use `_editing_cell == (-1, col)`; keys act on `_target()` (header cell or cursor).
- `CsvGrid` repaints in place: `_refresh_cell_display` (cells, `▏` + `EDITING_STYLE` while editing), `_render_column_label` (header) and `_set_column_width` mutate `Column.label` / `width` and call `_reflow()` (updates cell (0,0) with its own value and `update_width=True`). Only row insertion / its undo call `_load_data()` (which resets the cursor). Moving the cursor never notifies data changes.
- CSV invariants (easy to regress): unchanged files save byte-for-byte; grid edits re-serialize but restore the saved text when rows match again; ragged rows keep their length; the raw view text is kept verbatim until the grid edits it. No pandas.
- `.pdf` → `EditorTextArea` read-only after `pdfplumber` `extract_text(layout=True)`. Encrypted PDF → info modal error.
- `_open_file_in_tab` (every open the user asks for) dispatches: already open → focus; path in `_opening` (question or extraction pending) → ignored; `.pdf` → `_open_pdf_in_background` (thread worker, group `pdf`, `exit_on_error=False`; `Reading <name>…`; the worker waits on `FileManager.extract_pdf_text_isolated` = `python -I -m mufoed_cli.managers.pdf_reader` via `subprocess` (JSON on stdout): pdfplumber in a thread holds the GIL and stalls the UI, and `multiprocessing` cannot start while Textual owns `sys.stderr`; skips `call_from_thread` when the worker was cancelled, or quitting during an extraction deadlocks) → `_finish_pdf`; text / CSV above `LARGE_FILE_BYTES` (2 MiB, `FileManager.file_size`) → `ConfirmModal` → `_open_now`; else `_open_now` (`_build_editor` + `_add_opened_tab`). Session restore, `_reload_tab`, recovery and git restore keep calling `_build_editor` directly (synchronous, never ask). The cost of a big file is building `TextArea` / the CSV table on the UI thread (~0.3 s per MB), not reading it, so only PDFs leave the UI thread. `conftest.py` (autouse) makes `extract_pdf_text_isolated` extract in-process so tests can fake `pdfplumber`; `test_large_files.py` covers the real reader process.
- Tests waiting for a PDF use `conftest.wait_workers(pilot, "pdf")`, never `app.workers.wait_for_complete()`: the explorer's `DirectoryTree` keeps a `_loader` worker alive, so it never completes.
- `.md` → `EditorTextArea`, forced to markdown language.
- `.env`, `.env.*`, `*.env` → env language mode (bash parser + custom ENV query).
- Other text → `EditorTextArea` with detected language.

## Tab management (easy to regress)
- Opening an already-open file focuses existing tab (tracked by `TabManager._open_files`), never duplicates. Paths are registered **synchronously** in `add_tab` (before mounting) and again after save-as via `register_saved_path`.
- Deleting from the sidebar goes through `app.prompt_delete(path)` → `FileManager.trash` (send2trash) → optional `FileManager.delete_permanently`; affected tabs come from `TabManager.open_paths_under` (computed before deleting) and are closed with `close_tabs`.
- Dialogs are `ModalScreen[T]` that return their answer with `dismiss(...)`; nobody calls `pop_screen` by hand. Single-step dialogs use `push_screen(modal, callback)`; multi-step flows (`_save_as_flow`, `_resolve_unsaved`, `_close_flow`, `_quit_flow`) are workers that `await push_screen_wait(...)` (started via `_start_flow`, one at a time).
- `MufoedCliApp.check_action` disables every app shortcut while a `ModalScreen` is on top (Textual keeps App bindings active otherwise).
- `FilenamePromptModal(root=..., initial=...)` completes directories with `Tab` relative to the explorer root (`PathSuggester.completions`). Save As: `action_save_as` (Ctrl+Shift+S, kitty-protocol terminals only) and the palette command "save as".
- Starting with a missing file path creates it and opens it.
- Tab panes use `EditorTabPane` wrapper with type-safe `.editor` attribute (`EditorTextArea | CsvEditor | None`); `TabManager` and the app's save/close/quit helpers are typed against `EditableDocument`.
- Dirty tabs show `*` suffix, untitled ones too (`untitled-N*`). Quit/close path checks `editor.dirty`.
- Untitled files default to `.md` extension; `FilenamePromptModal` handles save-as flow.

## Languages (single source of truth)
- `mufoed_cli/editing/languages.py` `REGISTRY`: one `LanguageSupport` per language (name, `label` shown in the status bar, extensions / file-name rule, optional public tree-sitter `grammar` + `highlight_query`, `assistants`, `pairs`, `theme_scope`, `soft_wrap`). To add a language, add an entry; detection, highlighting, key dispatch and auto-pairs follow.
- `EditorTextArea._apply_language` registers grammars with `tree_sitter.Language(tree_sitter_x.language())` and rebuilds the assistants; `_on_key` runs them in order, then `PairsAssistant`.
- Test the assistants / `TextUtils` / `LanguageDetector` directly; `EditorTextArea` has no test-only delegates.

## Editing assists (all in EditorTextArea via assistants)
- JSON: auto-pairs, empty-pair backspace, key quote → `: ` assist, Enter appends trailing comma, `{`/`[` block expansion.
- Env: Enter/Space on key-only lines inserts `=`.
- Markdown: Enter on list items auto-continues (unordered keeps marker, ordered increments, preserves indent). Enter on empty list item exits.
- Pairs: prose (Markdown, plain text) auto-closes `( [ { "`; code also `'`. Typing a closer that is already to the right skips it; a quote right after a letter/digit never opens a pair; backspace deletes an empty pair; a selection is wrapped with the language's pairs.
- `Ctrl+D` duplicates selection or entire current line.
- `Ctrl+C`/`Ctrl+X` route through `pyperclip`.

## Theme system
- Scoped schema: `common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`. Scopes are real: an editor uses `common` + its language's scope (`LanguageSupport.theme_scope`: markdown, json, python, bash→shell, env; others `None` = `common` only). `ThemeLoader.styles_for(scope)` returns them; `build_text_area_theme(scope=...)` names the theme `mufoed_cli-<scope>` (`mufoed_cli` without scope) and `EditorTextArea._apply_language` registers/activates it. `ThemeLoader.load()` (flattened, last scope wins) is kept only for the `theme_manager` shim.
- Layers, merged token by token: `DEFAULT_THEME` ← bundled theme `theme/themes/<base>.json` (or `theme_path`) ← user `theme.json` in the configuration folder, `paths.user_theme_file()` (or `user_theme_path`); a `./theme.json` in the cwd is ignored. Each layer: scoped or flat legacy format, with aliases.
- Bundled themes: `available_themes()` / `theme_file(name)` (`THEMES_DIR`); each one is complete (14-colour `palette`, `ui`, the same tokens, only `$name` outside `palette`; `test_theme_presets.py` checks it). The user layer's `base` picks one (`ThemeLoader.base_name`, read in `__init__` before `theme_path`; unknown / non-string → `dracula`); an explicit `theme_path` ignores it. `base` is in `THEME_META_SECTIONS`. Palette "select theme" → `theme_select_provider` → `ThemeSelected` → `on_theme_selected` writes `base` first into the user `theme.json` (creating the configuration folder) keeping the other keys (refuses a non-object file), warns when the file has its own `palette`.
- Palette: `palette` / `ui` are meta sections (`THEME_META_SECTIONS`), accepted in scoped and flat layers (never tokens). `ThemeLoader.palette()` merges `DEFAULT_PALETTE` ← packaged ← user (`#rrggbb` only, lowercased) **first**; every layer's `$name` then resolves against that final palette (`StyleParser.parse(style, palette)`, `resolve_color`), so a user palette recolours the packaged tokens. `DEFAULT_THEME` and the bundled themes use only `$name` (tests compare them with `tests/fixtures/*_before_palette.json`). Editor base colours (`build_text_area_theme`) come from the palette.
- Forgiving: a missing/unreadable/non-object layer is ignored; an invalid style value (`StyleParser.try_parse` → None, including an unknown `$name`) keeps the previous layer's value; `csv.column_colors` drops invalid colours (all invalid → previous list); a palette colour that is not `#rrggbb` or an invalid `ui` role keeps the previous value. `StyleParser.parse` still raises.
- `keyword`, `function`, `comment` are also in `common` so languages without a scope keep them.
- `csv.column_colors` is a list (not a syntax token); colors wrap when columns exceed list length. CSV values come from `common` + `csv` (`ThemeLoader.csv_values`).
- App UI: `build_app_theme()` → Textual `Theme` `mufoed-cli` (`APP_THEME_NAME`) from `ThemeLoader.ui_colors()` (`DEFAULT_UI` roles ← `ui` layers, `$name` or `#rrggbb`), registered in `MufoedCliApp.__init__`; with the defaults it equals Textual's `dracula` (a test checks every field). Explorer git marks / filter match: `load_explorer_styles()` (`AsciiDirectoryTree._styles`, palette colours; the folder dot stays `dim`).
- Palette "edit theme" → `action_edit_theme`: creates the user `theme.json` with `{"palette": ...}` if missing (`paths.ensure_parent` + `atomic_write_text`), opens it, notes that changes apply after a restart (no hot reload).
- Backward compat via `mufoed_cli/theme/theme_manager.py` shim; new code imports from `mufoed_cli.theme`.

## Config
- `ConfigManager` persists to `config.json` in the user's configuration folder (`paths.config_file()`; the cwd never matters): CSV delimiter and column widths, sidebar width, `sessions`, `recent_files`, `keybindings`, `autosave_seconds`. CSV delimiter via `csv_delimiter` property; getter returns stored delimiter, setter writes to disk.
- Instances in different folders share `config.json`: every setter calls `_save_config(patch)`, which applies the patch in memory, re-reads the file (`_read_disk`, same validation as loading), applies the same patch there and writes that (in-memory config if the disk copy is missing/invalid). A setter's patch touches only its key (`sessions[root]`, `column_widths[path]`, recents merged with the disk list). Writing creates the folder (`paths.ensure_parent`).
- `FileManager` static methods: `disk_signature`, `create_file`, `create_folder`, `move`, `list_project_files`, `read_text_file`, `write_text_file`, `read_csv`, `save_document`, `trash`, `delete_permanently`, `extract_pdf_text`.
- Public API on `CsvGrid`: `get_row_values(row_index)` returns list of strings for a row.
