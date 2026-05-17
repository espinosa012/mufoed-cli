# vg-notebook — agent notes

## Project shape
- Modular architecture with clear separation of concerns:
  - `main.py`: App orchestration and UI coordination (729 lines)
  - `editor.py`: `EditorTextArea` + `CsvViewer` widgets
  - `theme/`: Theme system (parser, loader, builder)
  - `ui/`: Modals and custom widgets
  - `managers/`: Business logic (ConfigManager, FileManager, TabManager)
  - `editing/`: Language-specific editing assistants
- Packaging uses both `py-modules` and `packages` in `pyproject.toml`. Update packaging when adding new modules/packages.

## Run and test
- Launch: `bash vg-notebook.sh` or `uv run main.py [path]`.
- Test suite: `.venv/bin/python -m pytest tests/ -v`. Single file: `.venv/bin/python -m pytest tests/test_editor.py -v`.
- Tests use `pytest-asyncio` for `run_test()` harnesses (both `test_main.py` and `test_editor.py`).
- No lint/typecheck task is configured in repo.
- **Current test count: 173 tests** - all must pass before committing changes.

## Testing requirements (MANDATORY)

### When implementing new functionality:
1. **Write tests FIRST or alongside implementation** (TDD preferred)
2. Add tests in the appropriate test file:
   - `tests/test_main.py`: App-level functionality, modals, file operations
   - `tests/test_editor.py`: Editor features, editing assists, CSV viewer
   - `tests/test_theme_manager.py`: Theme loading, parsing, building
3. Test file structure follows the module being tested
4. Use descriptive test class names (e.g., `TestNewFeatureName`)
5. Each test method should test one specific behavior
6. **Run full test suite** before considering feature complete: `.venv/bin/python -m pytest tests/ -v`

### When modifying existing functionality:
1. **Identify affected tests** by running the test suite first
2. Update tests to match new behavior
3. If behavior change is significant, add new tests for edge cases
4. **Never delete tests** unless functionality is being removed entirely
5. Ensure all 173+ tests still pass after modifications

### Test writing guidelines:
- Use `pytest-asyncio` with `async with app.run_test() as pilot:` for Textual app tests
- Use `await pilot.pause()` to let async events process
- Mock external dependencies (file I/O, clipboard) when appropriate
- Test both success and error paths
- Include docstrings explaining what each test verifies

### Example test structure:
```python
class TestNewFeature:
    """Tests for the new feature functionality."""
    
    @pytest.mark.asyncio
    async def test_feature_basic_usage(self):
        """Test basic usage of the feature."""
        app = VgNotebookApp()
        async with app.run_test() as pilot:
            # Setup
            # Action
            # Assert
            pass
    
    @pytest.mark.asyncio
    async def test_feature_edge_case(self):
        """Test edge case handling."""
        # ...
```

## Behavior that is easy to regress
- App shortcuts are `Ctrl`-based on all OSes: `Ctrl+Q/S/W/B/N/T/A/Z/Y` and `Ctrl+1..9`.
- `Tab` behavior is widget-specific: in `EditorTextArea` it indents with 4 spaces; in `CsvViewer` `Tab` / `Shift+Tab` moves column (wrap-around).
- Clipboard operations are routed through `pyperclip` (editor + CSV); keep this for system clipboard behavior.
- Opening an already-open file must focus existing tab (tracked by `TabManager._open_files`), not create duplicates.
- Starting with a missing file path must create the file and open it.
- Tab panes use `EditorTabPane` wrapper with type-safe `editor` and `raw_csv_editor` attributes.

## File-type flows
- `.csv` opens in `CsvViewer` (editable cell grid, fixed header row, row/col status line, header highlight follows active data-column).
- `.pdf` opens read-only after `pdfplumber` extraction via `page.extract_text(layout=True)`; encrypted PDFs raise user-facing modal error.
- Other text files open in `EditorTextArea`; `.md` is forced to markdown language.

## Editing assists to preserve
- JSON mode: auto-pairs, empty-pair backspace delete, key quote -> `: ` assist, Enter can append trailing comma (including key with missing value), `{`/`[` block expansion.
- Env mode applies to `.env`, `.env.*`, and `*.env`; Enter/Space on key-only lines can insert `=`.
- `Ctrl+D` duplicates selection or current line.
- `Ctrl+C` / `Ctrl+X` with no selection operates on whole current line (including trailing newline).

## Theme system
- Theme package structure: `theme/` with `defaults.py`, `aliases.py`, `parser.py`, `loader.py`, `builder.py`.
- Use `StyleParser.parse()` for parsing style strings.
- Use `ThemeLoader` class for loading themes (OOP, not functional).
- Preferred schema is scoped (`common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`).
- `csv.column_colors` is a list config value (not a syntax token); colors wrap when columns exceed list length.
- Loader is intentionally forgiving: missing/malformed file falls back to defaults; flat legacy keys are still accepted.
- Backward compatibility maintained via `theme_manager.py` shim.

## Config and state
- CSV delimiter is persisted in `config.json` (key `csv.delimiter`); changing it via Settings modal writes the file and updates all open CSV viewers.
- Dirty tab label uses `*` for both editor and CSV tabs. Quit path checks both `editor` and `raw_csv_editor` attributes; only the first dirty tab gets a save/discard modal.
- Untitled files default extension is `.md`; `FilenamePromptModal` handles the save-as flow.

## Code quality standards
- **No PyCharm warnings**: Use type-safe APIs, avoid protected member access.
- Use public APIs: `csv_source_viewer` (property), `get_row_values()`, `remove_file_from_tracking()`.
- Follow SOLID principles: Single Responsibility, Open/Closed, etc.
- Add docstrings to all public methods and classes.
- Use type hints for function signatures.

## Manual verification after changes
- CSV-related changes: Open a CSV and verify `Tab`/`Shift+Tab` column navigation, header active-column highlight, and visible column-color wraparound.
- Theme changes: Verify both scoped and flat theme formats load correctly.
- UI changes: Test keyboard shortcuts and modal flows manually.
