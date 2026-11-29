# Proposal

## Why

Tres fallos de teclado y de información, confirmados con un guion en la app real el 2026-11-29:

- **B6 — Escape saca el foco del editor y no quita la selección.** El `TextArea` de Textual, con `tab_behavior="indent"`, usa Escape para pasar el foco al siguiente widget. Con texto seleccionado, Escape manda el foco a la barra lateral y la selección se queda.
- **B8 — Shift+RePág/AvPág no seleccionan.** No hay binding para ellas, así que ni siquiera mueven el cursor.
- **B13 — La barra de estado no sigue al cursor.** En un CSV, "Row: N" solo se actualiza al abrir o activar la pestaña: tras bajar 3 filas sigue en "Row: 1". En la vista de texto del CSV muestra la fila de la tabla, que no tiene sentido ahí. En los ficheros de texto la barra está vacía.

Es el primer change de la fase 3 de la hoja de ruta (`notes/analisis-2026-11-27.md`).

## What Changes

- **Escape en el editor**:
  - con selección, la quita y deja el cursor donde estaba el extremo activo;
  - sin selección, no hace nada.

  En ningún caso mueve el foco; para eso está `Alt+Tab`. Lo eligió el usuario.
- **Shift+RePág / Shift+AvPág** extienden la selección una página hacia arriba o hacia abajo, igual que RePág y AvPág mueven el cursor.
- **Barra de estado**:
  - **Ficheros de texto**: `Ln <línea>, Col <columna> | <lenguaje>`, con base 1. Con selección se añade `| <n> selected`, el número de caracteres seleccionados. Lo eligió el usuario.
  - **CSV en vista de tabla**: `Rows: <n> | Row: <fila> | <vista previa>` (el formato actual), pero se actualiza al mover el cursor.
  - **CSV en vista de texto**: igual que un fichero de texto, con el lenguaje `CSV`.
  - **Sin pestañas**: la barra queda vacía.
  - La barra se actualiza al mover el cursor o cambiar la selección, al cambiar de pestaña o de vista, al editar y al cambiar de lenguaje tras "guardar como".
- El nombre visible de cada lenguaje (`Markdown`, `JSON`, `Plain text`…) pasa a ser un campo del registro de lenguajes.
- Se elimina `EditorTextArea._on_cursor_move` y su watcher, un gancho para la barra de estado que nadie usa.

### Fuera de alcance

- Bindings de la vista de texto del CSV (Escape, Shift+RePág/AvPág, palabras): van en `csv-grid-ux`.
- Mostrar en la barra el fin de línea, el número de líneas o el modo de solo lectura. El usuario eligió la versión intermedia.

## Capabilities

### New Capabilities

- `status-bar`: qué muestra la barra de estado para cada tipo de pestaña y cuándo se actualiza.

### Modified Capabilities

- `text-editing`: se añaden "Escape en el editor" y "Selección por páginas".

## Impact

- **Código**:
  - `src/vg_notebook/editor.py`: Escape, bindings Shift+RePág/AvPág, se quita `_on_cursor_move`.
  - `src/vg_notebook/editing/keys.py` y `src/vg_notebook/editing/languages.py` (`label`).
  - `src/vg_notebook/app.py`: la barra de estado pasa a reaccionar a mensajes.
  - Módulo nuevo `src/vg_notebook/ui/status.py`: el texto de la barra como función pura.
- **Tests**: escenarios de teclado en `tests/test_editor.py` o un fichero nuevo, y tests de la barra de estado en la app y de la función pura.
- **Usuarios**: Escape ya no saca el foco del editor. Para cambiar de foco, `Alt+Tab`.
