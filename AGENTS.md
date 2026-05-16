# vg-notebook — Terminal Markdown Editor (Textual)

## Stack
- Python 3.10+, Textual framework, pyperclip
- Dependencies: `textual`, `pyperclip`

## Architecture
Three modules — do not merge:
- **`main.py`** — App orchestration, keybinding registration, ASCII-only DirectoryTree
- **`editor.py`** — Custom TextArea, tab wrappers, Markdown syntax highlighter
- **`theme_manager.py`** — Parses `theme.json` into Textual style dicts (tree-sitter tokens)

## Key Constraints (easy to get wrong)

### Tab key must insert 4 spaces
Textual's default `Tab` behavior shifts focus. In every TextArea, `Tab` **must** insert 4 spaces instead. This is the most likely thing to break.

### Keyboard shortcuts
All shortcuts always use **Ctrl**, regardless of OS (even on macOS). No `cmd+` variants. Bindings list:
- W close tab, 1-9 select tab by number, A select all, Z undo, Y redo, S save, Q quit, B toggle sidebar, N new file, T toggle focus

### theme.json schema
Maps tree-sitter token names (not arbitrary names) to Textual style strings. The actual tokens are defined in Textual's `markdown.scm` highlight query:
```
heading, heading.marker, bold, italic, strikethrough,
inline_code, text.literal, link.uri, link.label,
list.marker, punctuation.special, punctuation.delimiter,
info_string, string.escape
```
Example:
```json
{"heading": "bold #ff79c6", "link.uri": "underline #8be9fd", "inline_code": "#f1fa8c"}
```
Missing or malformed `theme.json` must be handled gracefully (fallback defaults), not crash.

### Tab dirty-state tracking
Each open tab tracks its own modified flag. Tab label shows `filename*` when dirty. Closing a dirty tab or quitting with unsaved changes must show a Save/Discard/Cancel modal — never silently lose work.

### Opening files
When a file is selected in DirectoryTree: if already open, switch to that tab; otherwise create a new tab. No duplicate tabs for the same file.

### Clipboard
Copy/cut/paste must go through `pyperclip` for system clipboard integration, not Textual's built-in clipboard only.

### Focus toggle
Provide `Ctrl+T` to toggle focus between the DirectoryTree sidebar and the active editor tab.

## Running
```bash
bash vg-notebook.sh
```
or `uv run main.py [path]` where `path` can be a file (auto-open tab) or directory (sidebar root). No build step. Install deps with `pip install textual pyperclip`.

## Testing
```bash
.venv/bin/python -m pytest tests/ -v
```
