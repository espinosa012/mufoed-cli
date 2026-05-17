# vg-notebook — agent notes

## Project shape
- Keep module boundaries: `main.py` (app orchestration/modals/file flows), `editor.py` (`EditorTextArea` + `CsvViewer`), `theme_manager.py` (theme parsing + CSV column palette).
- New modular structure for editing assistance (Jan 2026): `editing/` package with language-specific assistants in `editing/assistants/` (JSON, Markdown, ENV, auto-pairs).
- Packaging is module-based (`pyproject.toml` uses `py-modules = ["main", "editor", "theme_manager"]`), so avoid moving logic into new package paths without updating packaging.

## Run and test
- Launch: `bash vg-notebook.sh` or `uv run main.py [path]`.
- Test suite: `.venv/bin/python -m pytest tests/ -v`. Single file: `.venv/bin/python -m pytest tests/test_editor.py -v`.
- Tests use `pytest-asyncio` for `run_test()` harnesses (both `test_main.py` and `test_editor.py`).
- No lint/typecheck task is configured in repo.

## Behavior that is easy to regress
- App shortcuts are `Ctrl`-based on all OSes: `Ctrl+Q/S/W/B/N/T/A/Z/Y` and `Ctrl+1..9`.
- `Tab` behavior is widget-specific: in `EditorTextArea` it indents with 4 spaces; in `CsvViewer` `Tab` / `Shift+Tab` moves column (wrap-around).
- Clipboard operations are routed through `pyperclip` (editor + CSV); keep this for system clipboard behavior.
- Opening an already-open file must focus existing tab (`_open_files` map keyed by resolved path), not create duplicates.
- Starting with a missing file path must create the file and open it.
- Tab panes store editor references as `_vg_editor` (EditorTextArea) and `_vg_raw_editor` (CsvViewer); these are used throughout tab/save/quit/dirty logic.

## File-type flows
- `.csv` opens in `CsvViewer` (editable cell grid, fixed header row, row/col status line, header highlight follows active data-column).
- `.pdf` opens read-only after `pdfplumber` extraction via `page.extract_text(layout=True)`; encrypted PDFs raise user-facing modal error.
- Other text files open in `EditorTextArea`; `.md` is forced to markdown language.

## Editing assists to preserve
- JSON mode: auto-pairs, empty-pair backspace delete, key quote -> `: ` assist, Enter can append trailing comma (including key with missing value), `{`/`[` block expansion.
- Env mode applies to `.env`, `.env.*`, and `*.env`; Enter/Space on key-only lines can insert `=`.
- `Ctrl+D` duplicates selection or current line.
- `Ctrl+C` / `Ctrl+X` with no selection operates on whole current line (including trailing newline).

## Theme schema gotchas (`theme.json`)
- Preferred schema is scoped (`common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`).
- `csv.column_colors` is a list config value (not a syntax token); colors wrap when columns exceed list length.
- Loader is intentionally forgiving: missing/malformed file falls back to defaults; flat legacy keys are still accepted.

## Config and state
- CSV delimiter is persisted in `config.json` (key `csv.delimiter`); changing it via Settings modal writes the file and updates all open CSV viewers.
- Dirty tab label uses `*` for both editor and CSV tabs. Quit path checks both `_vg_editor` (EditorTextArea) and `_vg_raw_editor` (CsvViewer) dirty states; only the first dirty tab gets a save/discard modal (remaining dirty tabs are not individually prompted).
- Untitled files default extension is `.md`; `FilenamePromptModal` handles the save-as flow. `_prompt_filename_and_save` routes saves through `CsvViewer` vs `EditorTextArea` dispatch.

## Manual verification after CSV-related changes
- Open a CSV and verify `Tab`/`Shift+Tab` column navigation, header active-column highlight, and visible column-color wraparound.
