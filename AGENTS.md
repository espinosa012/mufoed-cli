Create a terminal-based text editor written in Python using the Textual framework. The application must support opening, editing, and saving any text file regardless of its extension, but it will be highly specialized in rendering Markdown files.

Please implement the application following these core requirements:

1. Technology Stack & Multiplatform OS Integration:
   - Language: Python 3.10+
   - UI Framework: Textual (use modern widgets like TextArea, TabbedContent, TabPane, DirectoryTree, Header, and Footer).
   - Dependencies: 'textual' and 'pyperclip' (for system clipboard integration).
   - The application must dynamically adapt its shortcuts based on 'sys.platform': use 'cmd+' modifiers if running on macOS ('darwin') and 'ctrl+' modifiers if on Windows ('win32') or Linux ('linux'). Use pathlib for all path operations.

2. Appearance & Dark Theme:
   - The application must use a "Dark Theme" by default. Set the App's palette preference to dark.
   - Implement a theme engine that loads a color scheme from a 'theme.json' file.
   - The JSON schema should map Markdown syntax elements to Textual style properties (e.g., {"heading_1": "bold cyan", "code_block": "green", "bold": "bold white"}). Ensure high visibility against a dark background.

3. Multi-Tab Core Text Editor & Tab Behavior:
   - Use Textual's 'TabbedContent' and 'TabPane' widgets to support multiple open files simultaneously.
   - Selecting a file from the DirectoryTree should check if it's already open. If it is, switch to that tab; if not, dynamically create a new tab with a 'TextArea' containing the file's content and focus it.
   - Each tab's header must display the filename, adding an asterisk (e.g., "main.py*") if the file has unsaved changes.
   - CRITICAL INDENTATION BEHAVIOR: Pressing the physical 'Tab' key while editing text inside any TextArea must insert standard indentation (4 spaces) instead of switching tabs or shifting UI focus.

4. OS-Specific Shortcuts & Text Editing Standards:
   - Dynamically bind the following shortcuts based on the OS (Cmd for Mac, Ctrl for Windows/Linux):
     * Close Current Tab: Cmd+W (Mac) / Ctrl+W (Windows/Linux).
     * Select Tab by Number: Cmd+[1-9] (Mac) / Ctrl+[1-9] (Windows/Linux) to switch directly to the corresponding tab.
     * Select All Text: Cmd+A (Mac) / Ctrl+A (Windows/Linux).
     * Undo Last Operation: Cmd+Z (Mac) / Ctrl+Z (Windows/Linux).
     * Redo Operation: Cmd+Y (Mac) / Ctrl+Y (Windows/Linux).
     * Save Current File: Cmd+S (Mac) / Ctrl+S (Windows/Linux).
     * Quit Application: Cmd+Q (Mac) / Ctrl+Q (Windows/Linux).
   - Ensure standard text editing behavior leveraging Textual's native TextArea capabilities:
     * Text Selection: Holding 'Shift' while using the arrow keys must select text.
     * Word Navigation: Moving the cursor with 'Option + Left/Right' (Mac) or 'Ctrl + Left/Right' (Windows/Linux) must jump across full words.
     * Standard Clipboard: Ensure Cmd+C/X/V (Mac) and Ctrl+C/X/V (Windows/Linux) integrate seamlessly with the system clipboard via 'pyperclip'.

5. Agile Navigation:
   - Implement 'Cmd+B' (Mac) / 'Ctrl+B' (Windows/Linux) to toggle the visibility of the File Explorer sidebar (collapse/expand).
   - Implement a fast keybinding (e.g., 'Ctrl+N' or similar unmapped global key) to toggle focus between the File Explorer sidebar and the current active Editor Tab.

6. Save, Discard, and Modals:
   - Track the modified/dirty state independently for each open tab.
   - If the user attempts to close a tab (Cmd/Ctrl+W) or quit the application (Cmd/Ctrl+Q) while any tab has unsaved changes, display a Modal Dialog with options to: "Save", "Discard Changes", or "Cancel".

7. Code Architecture:
   - Separate the logic into clean modules: 'main.py' (App orchestration and OS shortcut binding), 'editor.py' (Customized text area with tab wrappers and markdown highlighting), 'theme_manager.py' (JSON parser).

Provide the complete file structure and code for this application. Ensure it handles exceptions gracefully (e.g., missing theme.json or permission denied when opening files).
