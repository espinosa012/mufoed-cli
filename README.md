# vg-notebook

`vg-notebook` is a terminal-based multi-tab text editor built with [Textual](https://textual.textualize.io/), with a strong focus on Markdown editing.

It includes:

- multi-tab editing
- file explorer sidebar
- system clipboard support
- custom Markdown syntax highlighting (including different colors for h1..h6)
- safe save/discard prompts for unsaved changes

## Requirements

- Python 3.10+
- `uv` installed (recommended), or `pip`

## Quick Start

From the project root:

```bash
bash vg-notebook.sh
```

This script will:

1. create `.venv` if missing
2. install required dependencies
3. run the app with `uv run main.py`

## Start with a Specific Path

You can launch with an optional path argument:

```bash
bash vg-notebook.sh path/to/file.md
```

or

```bash
bash vg-notebook.sh path/to/directory
```

- If you pass a file, it opens automatically in a tab.
- If you pass a directory, the sidebar starts at that directory.

You can also run directly:

```bash
uv run main.py [path]
```

## Core Behavior

### Tabs

- One tab per file (no duplicate tabs for the same path).
- Dirty tabs display `*` in the tab title.
- Closing a dirty tab shows a confirmation modal.

### New Files

- `Ctrl+N` creates a new untitled tab.
- Untitled files are saved on demand:
  - the app asks for a filename in a centered input modal
  - if no extension is provided, `.md` is used by default

### File Explorer

- ASCII-only tree icons (terminal-friendly look).
- Open files by selecting them in the sidebar.
- `Delete` on a selected file/folder asks for confirmation.

### Save / Close Safety

- Unsaved changes trigger a modal before close/quit.
- Modal options:
  - `Yes`: save then continue
  - `No`: discard and continue
  - `Esc`: cancel

## Keyboard Shortcuts

All app shortcuts use `Ctrl` across platforms.

- `Ctrl+N` - New file
- `Ctrl+S` - Save current file
- `Ctrl+W` - Close current tab
- `Ctrl+Q` - Quit app
- `Ctrl+B` - Toggle sidebar
- `Ctrl+T` - Toggle focus (sidebar/editor)
- `Ctrl+A` - Select all
- `Ctrl+Z` - Undo
- `Ctrl+Y` - Redo
- `Ctrl+1..9` - Jump to tab by index

### Text Editing (Editor)

- `Tab` inserts 4 spaces (does not change widget focus)
- `Shift + Arrow keys` selects text
- `Ctrl + Left/Right` moves by word
- `Ctrl + Shift + Left/Right` selects by word
- `Ctrl + Backspace/Delete` deletes word left/right

On macOS, the editor also supports:

- `Cmd+C`, `Cmd+X`, `Cmd+V` for copy/cut/paste
- `Cmd+A` for select all
- `Option + Left/Right` and `Option + Shift + Left/Right` for word movement/selection
- `Option + Backspace/Delete` for word deletion

## Markdown Features

Markdown files use custom syntax highlighting with tree-sitter.

- h1..h6 have distinct colors
- links, list markers, inline code, escapes, and punctuation are styled
- pressing `Enter` on list items auto-continues lists:
  - unordered lists keep the marker (`-`, `*`, `+`)
  - ordered lists increment numbers (`1.` -> `2.`)
  - indentation level is preserved
- pressing `Enter` on an empty list item exits the list

## Theme Configuration

Theme values come from `theme.json`.

You can customize styles using tree-sitter token keys. For headings by level, use:

- `heading_1` .. `heading_6`
- `heading_1.marker` .. `heading_6.marker`

Example:

```json
{
  "heading_1": "bold #ff79c6",
  "heading_2": "bold #ffb86c",
  "heading_3": "bold #f1fa8c",
  "heading_4": "bold #50fa7b",
  "heading_5": "bold #8be9fd",
  "heading_6": "bold #bd93f9"
}
```

If `theme.json` is missing or invalid, the app falls back to built-in defaults.

## Testing

Run the test suite with:

```bash
.venv/bin/python -m pytest tests/ -v
```

## Project Structure

- `main.py` - app orchestration, keybindings, modals, sidebar/tab management
- `editor.py` - custom TextArea behavior, clipboard integration, list editing helpers
- `theme_manager.py` - theme parsing and TextArea theme building
- `theme.json` - user-editable syntax style configuration
- `vg-notebook.sh` - setup + run script
