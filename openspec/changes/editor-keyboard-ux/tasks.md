# Tasks

## 1. Línea base

- [ ] 1.1 Ejecutar la puerta completa y los recorridos existentes, y guardar el resultado del guion de sondeo (Escape, Shift+RePág/AvPág, barra de estado) como referencia
- [ ] 1.2 Añadir tests que fallan hoy, con teclas reales en la app o en un harness:
  - Escape con y sin selección (foco y texto).
  - Shift+AvPág / Shift+RePág.
  - Barra de estado de texto, tabla CSV, vista de texto CSV, cambio de pestaña y sin pestañas.

## 2. Escape

- [ ] 2.1 `EditorTextArea._on_key` intercepta Escape antes de los asistentes, también en solo lectura: si hay selección la quita (`Selection.cursor(end)`); nunca llama a `super()` ni mueve el foco
- [ ] 2.2 Test de regresión: Escape dentro de un diálogo abierto encima del editor sigue cancelando el diálogo

## 3. Selección por páginas

- [ ] 3.1 Añadir `SHIFT_PAGE_UP` y `SHIFT_PAGE_DOWN` a `editing/keys.py`
- [ ] 3.2 `action_cursor_page_up/down(select=False)` y las bindings `cursor_page_*(True)` en `EditorTextArea`
- [ ] 3.3 Tests: RePág/AvPág sin Shift se comportan igual que antes

## 4. Barra de estado

- [ ] 4.1 `LanguageSupport.label` en todas las entradas del registro y en `PLAIN_TEXT`, con un test que lo exija
- [ ] 4.2 Propiedades públicas de solo lectura en `CsvEditor` (`current_view`, `grid`, `raw_editor`) para lo que hoy la app lee de atributos privados
- [ ] 4.3 `ui/status.py` con `text_status`, `csv_grid_status` y `status_for`, más tests unitarios
- [ ] 4.4 `VgNotebookApp._refresh_status()` y los manejadores `on_text_area_selection_changed` y `on_data_table_cell_highlighted`, que solo refrescan si el mensaje viene de la pestaña activa. Llamarlo desde la activación de pestaña, el cambio de vista, `Cleared` y `on_document_state_changed`. Eliminar `_update_status_for_content`, `_update_csv_editor_status` y `_clear_csv_status`.
- [ ] 4.5 Eliminar `EditorTextArea._on_cursor_move` y `watch_cursor_coordinate`

## 5. Documentación

- [ ] 5.1 README y AGENTS.md:
  - Escape;
  - Shift+RePág/AvPág, con la advertencia de los terminales que se quedan la tecla;
  - la barra de estado;
  - `LanguageSupport.label`.
- [ ] 5.2 Marcar B6, B8 y B13 como resueltos en `notes/analisis-2026-11-27.md`

## 6. Verificación

- [ ] 6.1 Puerta completa en verde (comprobando los códigos de salida) y `openspec validate editor-keyboard-ux --strict`
- [ ] 6.2 Repetir el guion de sondeo y comparar: Escape, Shift+RePág/AvPág y barra de estado corregidos
- [ ] 6.3 Recorridos guionizados existentes sin regresiones
- [ ] 6.4 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
