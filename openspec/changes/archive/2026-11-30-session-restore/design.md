# Design

## Context

- `ConfigManager` guarda `config.json` en la carpeta de trabajo, de forma atómica. Valida cada sección al leer y descarta lo que no tiene la forma esperada.
- `_open_file_in_tab(path)` lee el fichero, crea el editor y llama a `TabManager.add_tab`. Esta pone la ruta en `_open_files` y monta la pestaña en un worker (`add_pane` → `mount` → `show_tab` → `focus`). Por eso, varias aperturas seguidas terminan en un orden y con un foco no deterministas, y el cursor no se puede fijar hasta que el editor está montado.
- `action_quit` sale directamente o lanza `_quit_flow`, que resuelve los editores sin guardar uno a uno y quita sus pestañas antes de `exit()`.
- Patrón existente: `file_open_provider(root)` y `OpenFileRequested` para abrir desde la paleta.

## Goals / Non-Goals

**Goals**
- Sesión por raíz: ficheros, pestaña activa y cursor de texto.
- Restauración determinista.
- Recientes en la paleta.

**Non-Goals**
- Guardado continuo, desplazamiento, vistas del CSV o de Markdown.

## Decisions

### D1. Datos en `config.json`
- **`"sessions"`**: `{ "<raíz absoluta>": {"files": [{"path": str, "cursor": [fila, col] | null}], "active": int} }`.
- **`"recent_files"`**: `[str]`, con 20 como máximo.

`_load_config` descarta las entradas mal formadas (tipos incorrectos, `active` fuera de rango → 0).

API:

- `session_for(root) -> Session | None`, donde `Session` es un `TypedDict`;
- `set_session(root, files, active)`;
- `recent_files`, una propiedad;
- `add_recent_file(path)`, que quita los duplicados, pone el fichero delante y recorta.

### D2. Capturar al salir
`_session_snapshot()` recorre las pestañas en orden. Por cada `EditableDocument` con `file_path`:

- guarda la ruta absoluta;
- guarda `cursor_location` si es un `EditorTextArea`, o `None`.

La pestaña activa se traduce a su índice dentro de esa lista, o 0 si es una sin nombre.

Se captura al principio de `action_quit`, antes de que `_quit_flow` quite pestañas. Se escribe con `set_session` justo antes de `exit()`, tanto en la salida directa como al final de `_quit_flow`, así que si se cancela no se escribe.

### D3. Restaurar en secuencia
- `TabManager.add_tab_async(content, label, path)` hace `add_pane`, `mount`, `show_tab` y `focus` con `await`. `add_tab` pasa a ser `run_worker(add_tab_async(...))`, sin cambiar su comportamiento.
- `_build_editor(path) -> EditorTextArea | CsvEditor | None` extrae de `_open_file_in_tab` la lectura y la creación del editor, con los mismos errores y avisos.
- `on_mount`: sin fichero de arranque y con una sesión para la raíz, lanza el worker `_restore_session()`. Para cada fichero existente:
  1. construye el editor;
  2. `await add_tab_async`;
  3. si es de texto y tiene cursor, fija `cursor_location` ajustado al documento y hace `scroll_cursor_visible()`.

  Al final activa la pestaña que estaba activa con `focus_open_file`.

### D4. Recientes
- `_open_file_in_tab`, cuando abre con éxito, y `_save_content`, tras guardar con nombre, llaman a `config_manager.add_recent_file(path)`.
- `recent_files_provider(paths, root)` sigue el patrón de `file_open_provider`:
  - `discover` y `search` en orden de lista;
  - muestra la ruta relativa a la raíz si está dentro, o con `~` si no;
  - publica `OpenFileRequested`.
- La acción `open_recent` filtra los que existen y abre `CommandPalette(placeholder="Open recent…")`. `EditorCommandProvider` añade "open recent".

## Risks / Trade-offs

- **`config.json` crece con una entrada por carpeta raíz.** Es pequeño; se puede limpiar más adelante.
- **Los tests no deben escribir en el repositorio.** El `config.json` se crea en la carpeta de trabajo, que `conftest.py` ya redirige a `tmp_path`.

## Migration Plan

Las claves nuevas son opcionales: los `config.json` existentes siguen siendo válidos.

## Open Questions

_Ninguna._
