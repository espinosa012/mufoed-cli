# Proposal

## Why

Los atajos están fijos en el código. Algunos no llegan en ciertos terminales (`Ctrl+Shift+S`, `Shift+Enter`) o chocan con los del terminal o el sistema, y no hay forma de cambiarlos (`notes/analisis-2026-11-27.md` §10, punto 11). Es el siguiente change de la fase 4.

## What Changes

- **Clave `keybindings` en `config.json`**, que asocia el ID de un atajo a una tecla o a varias separadas por comas:

  ```json
  {"keybindings": {"find": "ctrl+k", "save_file": "ctrl+s,f2"}}
  ```

  Al arrancar, esas teclas sustituyen a las de serie, y el pie de atajos muestra las nuevas.
- **IDs configurables**:
  - los atajos de la app, con su nombre de acción: `quit`, `save_file`, `save_as`, `close_tab`, `toggle_sidebar`, `new_file`, `toggle_focus`, `open_command_palette`, `select_all`, `undo`, `redo`, `toggle_view`, `quick_open`, `find`, `replace`, `go_to_line`, `next_tab`, `previous_tab` y `select_tab_1` … `select_tab_9`;
  - del editor, `duplicate_selection_or_line` y `toggle_word_wrap`.
- **Errores**:
  - un ID desconocido o una tecla con formato no válido se ignora y se avisa al arrancar: `Ignored shortcuts in config.json: …`;
  - si una tecla nueva choca con otro atajo de la app, gana la nueva y se avisa una vez: `Shortcut clash: …`;
  - si la usa además el editor, el CSV o el explorador (por ejemplo, `f6` selecciona la línea en el editor), ahí conserva su función y se avisa.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Usar el keymap de Textual (`App.set_keymap`)** y no reescribir las bindings a mano.
- **IDs iguales a los nombres de acción**, que ya aparecen en el código y en la documentación.
- **Sin editor de atajos en la interfaz**: se edita `config.json` y se reinicia.

### Fuera de alcance

- Cambiar los atajos internos de la tabla CSV, del explorador y de la barra de búsqueda.
- Recargar los atajos sin reiniciar.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `app-configuration`: se añaden "Atajos configurables" y "Atajos no válidos o en conflicto".

## Impact

- **Código**:
  - `app.py`: IDs en las bindings, `CONFIGURABLE_SHORTCUTS`, validación, `set_keymap` en `on_mount` y `handle_bindings_clash`;
  - `editing/text_keys.py`: IDs en dos bindings;
  - `ConfigManager.keybindings`.
- **Tests**: un fichero nuevo, `tests/test_shortcuts_config.py`.
