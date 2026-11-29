# Tasks

## 1. Línea base

- [x] 1.1 Ejecutar la puerta completa y los recorridos existentes, y guardar como referencia la salida de los guiones de sondeo:
  - `probe_csv.py`: B11, B12, B14, B18, B19 y la vista de texto;
  - `probe_perf.py`: coste de `_load_data` y de la cabecera con 10 000 filas.
- [x] 1.2 Repetir con la versión instalada de Textual la prueba de `_reflow` (D2): mutar `Column.width` / `label` más `update_cell` cambia el ancho y la etiqueta renderizados
- [x] 1.3 Añadir tests que fallan hoy, con teclas reales:
  - cabecera (renombrar, cambiar de columna, Esc, deshacer, barra de estado);
  - celda en edición visible;
  - Backspace con deshacer;
  - ensanchar sin perder la posición;
  - teclado de la vista de texto (Alt+Shift+→, Tab, Ctrl+D, Escape).

## 2. Cabecera

- [x] 2.1 `CsvGrid._header_column` / `header_column`, entrar y salir (`show_cursor`), y teclas en la cabecera según D1
- [x] 2.2 `CsvGrid.HeaderHighlighted`, publicado al entrar, al cambiar de columna y al salir
- [x] 2.3 Pasar a teclas reales los tests de `test_csv_editor.py` que hoy llaman a `_start_edit()` / `_apply_edit_buffer()` para la cabecera

## 3. Pintado sin reconstruir

- [x] 3.1 `_styled_cell(..., editing=)`, `EDITING_STYLE` y el cursor `▏` en la celda en edición
- [x] 3.2 `_render_column_label`, `HEADER_SELECTED_STYLE` y `_reflow()`; `_show_value(-1, …)` sin `_load_data`
- [x] 3.3 `_set_column_width` para teclado, ratón y el setter `column_widths`. Test: `_load_data` no se llama, y el cursor y el `scroll_y` se conservan
- [x] 3.4 Eliminar `CsvGrid.watch_cursor_coordinate` y la notificación de `on_mount`. Siguen en verde los tests de "Abrir no marca cambios"

## 4. Backspace

- [x] 4.1 Backspace en navegación igual que Supr (D3), también con la cabecera seleccionada

## 5. Vista de texto

- [x] 5.1 `editing/text_keys.py` con `KeyboardTextArea` (bindings, portapapeles, duplicar, páginas, Escape, cerrar pestaña). `EditorTextArea` hereda de ella sin cambiar su comportamiento: siguen en verde `test_editor.py` y `test_editor_keyboard_ux.py`
- [x] 5.2 `CsvRawEditor(KeyboardTextArea)` con `tab_behavior="indent"` e `indent_type="tabs"`, sin bindings propias
- [x] 5.3 `test_package.py` importa el módulo nuevo; `text_keys.py` no importa widgets de la app

## 6. Barra de estado

- [x] 6.1 `csv_grid_status(..., header=)` y `status_for` con `header_column`, con tests unitarios
- [x] 6.2 `VgNotebookApp.on_csv_grid_header_highlighted`, con la comprobación de pestaña activa

## 7. Documentación

- [x] 7.1 README:
  - atajos de la tabla (cabecera, Backspace);
  - teclado de la vista de texto, con Tab insertando un tabulador.
- [x] 7.2 AGENTS.md:
  - `KeyboardTextArea`;
  - estado de cabecera;
  - `_reflow` y anchos sin `_load_data`;
  - `HeaderHighlighted`.
- [x] 7.3 `notes/analisis-2026-11-27.md`: marcar B11, B12, B14, B18 y los puntos de §6 de la tabla como resueltos, y añadir B19

## 8. Verificación

- [x] 8.1 Puerta completa en verde (ruff, formato, pyright con 0 errores, pytest), comprobando los códigos de salida, y `openspec validate csv-grid-ux --strict`
- [x] 8.2 Repetir los guiones de sondeo y comparar: B11, B12, B14, B18, B19 y vista de texto corregidos; widen y cabecera sin `_load_data`
- [x] 8.3 Recorridos guionizados existentes sin regresiones
- [ ] 8.4 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
