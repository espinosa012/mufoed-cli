# vg-notebook — agent notes

## Project shape
- `main.py`: `VgNotebookApp(App)` — app orchestration, bindings, modals, sidebar/tab management
- `editor.py`: `EditorTextArea` (main text editor with language assistants)
- `editors/csv_editor.py`: `CsvEditor(Container)` — grid + raw views, `CsvGrid(DataTable)`, `CsvRawEditor(TextArea)`
- `managers/`: `ConfigManager`, `FileManager`, `TabManager`
- `editing/`: language assistants under `assistants/`
- `theme/`: parser, loader, builder, defaults, aliases — plus `theme_manager.py` backward-compat shim
- `ui/`: modals (`ui/modals/`), widgets (`ui/widgets/`)
- `pyproject.toml` `py-modules`: `["main", "editor", "theme_manager"]` (the shim imports `from theme` internally). `packages`: `["ui", "ui.modals", "ui.widgets", "managers", "editing", "editing.assistants", "editors", "theme"]`

## Run and test
- Launch: `bash vg-notebook.sh` or `uv run main.py [path]`.
- Tests: `.venv/bin/python -m pytest tests/ -v` (189 tests, `pytest-asyncio`, Textual `run_test()` harness).
- Single file: `.venv/bin/python -m pytest tests/test_editor.py -v`.
- No lint/typecheck task configured.

## Testing
- Test files: `test_main.py`, `test_editor.py`, `test_csv_editor.py`, `test_theme_manager.py`.
- Apps created with `app = VgNotebookApp()` + `async with app.run_test() as pilot:`. Use `await pilot.pause()` to let async events settle.
- `test_editor.py` uses `_EditorHarnessApp(App)` helper for isolated editor tests.
- Mock `pyperclip` and file I/O when appropriate. Test both success and error paths.
- All 189 tests must pass before committing.

## Shortcuts (from code — README is stale on some)
- App-level (Ctrl on all OSes): `Ctrl+Q/S/W/B/N`, `Ctrl+P` (command palette), `Ctrl+,` (CSV toggle), `Ctrl+PgDown/PgUp` (next/prev tab), `Ctrl+1..9` (select tab).
- Editor-level (in `EditorTextArea.BINDINGS`): `Ctrl+D` (duplicate), `Ctrl+A/Z/Y`, `Super+C/X/V` (macOS clipboard), `Ctrl/Alt+Backspace/Delete` (word delete), `Ctrl/Alt+Left/Right` (word nav), `Ctrl/Alt+Shift+Left/Right` (word select).
- Toggle focus: `Alt+Tab` (not `Ctrl+T`).
- `Tab` in EditorTextArea: 4-space indent (not widget focus change). In CsvGrid: `Tab`/`Shift+Tab` column navigation (wraps around).

## File-type flows
- `.csv` → `CsvEditor` (grid + raw toggle via `Ctrl+,`). Delimiter from `config.json` (`csv.delimiter`); settings modal persists changes and updates all open CSV viewers.
- `.pdf` → `EditorTextArea` read-only after `pdfplumber` `extract_text(layout=True)`. Encrypted PDF → info modal error.
- `.md` → `EditorTextArea`, forced to markdown language.
- `.env`, `.env.*`, `*.env` → env language mode (bash parser + custom ENV query).
- Other text → `EditorTextArea` with detected language.

## Tab management (easy to regress)
- Opening an already-open file focuses existing tab (tracked by `TabManager._open_files`), never duplicates.
- Starting with a missing file path creates it and opens it.
- Tab panes use `EditorTabPane` wrapper with type-safe `.editor` attribute (`EditorTextArea | CsvEditor | None`).
- Dirty tabs show `*` suffix. Quit/close path checks `getattr(content, "dirty", False)` on `.editor`.
- Untitled files default to `.md` extension; `FilenamePromptModal` handles save-as flow.

## Editing assists (all in EditorTextArea via assistants)
- JSON: auto-pairs, empty-pair backspace, key quote → `: ` assist, Enter appends trailing comma, `{`/`[` block expansion.
- Env: Enter/Space on key-only lines inserts `=`.
- Markdown: Enter on list items auto-continues (unordered keeps marker, ordered increments, preserves indent). Enter on empty list item exits.
- Pairs: auto-close `""`, `()`, `{}`, `[]`, backspace handling for empty pairs.
- `Ctrl+D` duplicates selection or entire current line.
- `Ctrl+C`/`Ctrl+X` route through `pyperclip`; with no selection, Textual's TextArea default handles the whole line.

## Theme system
- Scoped schema: `common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`.
- `csv.column_colors` is a list (not a syntax token); colors wrap when columns exceed list length.
- `ThemeLoader` is forgiving: missing/malformed → falls back to `DEFAULT_THEME`. Flat legacy keys still accepted.
- Backward compat via `theme/theme_manager.py` shim; new code imports from `theme` package.
- Editor imports: `from theme.theme_manager import build_text_area_theme` (shim).

## Config
- `ConfigManager` persists to `config.json`. CSV delimiter via `csv_delimiter` property; getter returns stored delimiter, setter writes to disk.
- `FileManager` static methods: `read_text_file`, `save_editor`, `parse_csv`, `save_csv_editor`, `extract_pdf_text`.
- Public API on CsvEditor: `get_row_values(row_index)` returns list of strings for a row.
