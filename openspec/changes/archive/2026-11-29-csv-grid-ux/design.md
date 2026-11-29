# Design

## Context

- `CsvGrid(DataTable)` usa `cursor_type = "cell"`. El cursor de `DataTable` nunca puede estar en la cabecera.
- Hoy el "modo cabecera" es `_editing_cell = Coordinate(-1, col)`, con el cursor en `(0, 0)`. La siguiente tecla imprimible ve `cursor_coordinate != _editing_cell`, confirma la cabecera sin cambios y empieza a editar `(0, 0)` (B18). Los tests lo esquivan llamando a `_start_edit()` / `_apply_edit_buffer()`.
- La edición escribe en el documento a cada tecla (`_apply_edit_buffer`) y pinta la celda con `_refresh_cell_display`. No hay marca visual de edición (B14).
- `_load_data()` hace `clear(columns=True)`, vuelve a añadir columnas y filas y pone el cursor en `(0, 0)`. Lo llaman:
  - el cambio de ancho por teclado y por ratón (cada píxel);
  - cada pulsación sobre la cabecera (`_show_value(-1, …)`);
  - insertar o deshacer filas.

  Con 10 000 filas cuesta unos 0,17 s, y pierde el cursor y el desplazamiento (B21).
- `Column` de `DataTable` es un dataclass público con `label` y `width`. Una prueba con Textual 8.2.6 en una tabla de 10 000 filas mostró que:
  - mutar `label` / `width` y llamar a `refresh()` o a `refresh_column()` no recalcula el ancho;
  - un `update_cell(...)` posterior sobre cualquier celda sí lo recalcula y vuelve a pintar la cabecera, en unos 0,05 s.
- `CsvGrid.watch_cursor_coordinate` llama a `_notify_data_changed` en cada movimiento, aunque no cambia ningún dato.
- `CsvRawEditor(TextArea)` tiene su propia lista corta de bindings. En ella `Alt+Shift+←/→` no seleccionan (B12), y `Ctrl+D` es el `delete_right` de Textual. Con `tab_behavior="focus"` (el valor por defecto), `Tab` mueve el foco.
- `EditorTextArea` reúne el teclado del editor:
  - bindings: palabras, `Shift+flechas`, `Shift+RePág/AvPág`, `Super+C/X/V`, `Ctrl+D`, `Ctrl+W`;
  - acciones: portapapeles con `pyperclip`, duplicar, páginas con selección, Escape.

  Todo ello está mezclado con lo propio del editor: lenguaje, asistentes, estado sucio, `EditableDocument`.

## Goals / Non-Goals

**Goals**
- Cabecera seleccionable y editable con el teclado, visible y con deshacer.
- Celda en edición visible.
- Backspace con deshacer.
- Anchos y cabecera sin reconstruir la tabla ni perder la posición.
- La vista de texto con el mismo teclado que el editor.

**Non-Goals**
- Insertar filas sin reconstruir la tabla (`DataTable` no permite insertar en medio).
- Mover el cursor dentro de la celda en edición.
- Estilos de edición configurables en el tema.

## Decisions

### D1. Estado de cabecera explícito en `CsvGrid`
Nuevo atributo `_header_column: int | None`, con la propiedad pública de solo lectura `header_column`. Se deja de usar la fila `-1` en `_editing_cell` como "modo".

- **Entrar.** `action_move_to_header` (Home / Ctrl+↑) confirma la edición en curso. Después fija `_header_column = cursor_column` y pone `show_cursor = False`, una propiedad pública de `DataTable`.
- **Estando en la cabecera**, `on_key` atiende primero:
  - `←` / `→`: cambian `_header_column` dentro de los límites.
  - Imprimible: empieza a editar `(-1, col)` sustituyendo. `F2` lo hace conservando el valor.
  - `Enter`: confirma y sale a `(0, col)`.
  - `Tab` / `Shift+Tab`: confirman, cambian de columna y empiezan a editar la nueva, igual que en las celdas.
  - `Esc`: cancela la edición si la hay; sin edición, sale. `↓` también sale.
  - `↑` y `Home`: no hacen nada.
- **Salir** pone `_header_column = None`, `show_cursor = True` y `cursor_coordinate = (0, col)`.
- Las bindings de flechas de `CsvGrid` son de nivel widget, sin `priority`. Por eso `on_key` actúa antes que ellas, con `stop()` + `prevent_default()`, como ya hace con la edición.
- Deshacer usa las mismas `UndoEntry("cell", -1, col, previo)`, que ya funcionan con la fila `-1`.
- Al cambiar `_header_column`, el grid publica `CsvGrid.HeaderHighlighted(grid, column)` (`column` es `None` al salir). La app lo usa para refrescar la barra de estado, igual que `CellHighlighted`.

*Alternativa descartada:* un diálogo para renombrar la columna. El usuario eligió resaltar la celda de cabecera.

### D2. Pintar sin reconstruir: `_render_column_label` y `_render_cell`
- **Celda en edición.** `_styled_cell(value, col, editing=False)` añade el cursor y el estilo cuando `editing=True`: `Text(value + "▏", style=f"{color} {EDITING_STYLE}")`, con la constante `EDITING_STYLE = "underline bold"`. `_refresh_cell_display` pinta en modo edición la celda que coincide con `_editing_cell`.
- **Cabecera.** `_render_column_label(col)` pone en `ordered_columns[col].label` un `Text` con el nombre:
  - si está seleccionada, con `HEADER_SELECTED_STYLE = "reverse bold"`;
  - si se está editando, con el cursor `▏` y `EDITING_STYLE`.

  Después llama a `_reflow()`.
- **`_reflow()`** fuerza a `DataTable` a recalcular anchos y cabecera: llama a `update_cell` sobre la celda `(0, 0)` con su mismo contenido (API pública). Si la tabla no tiene filas, usa `refresh(layout=True)`, que basta porque no hay celdas que medir.
- **Ancho.** `_set_column_width(col, width)` actualiza `_column_widths[col]` y `ordered_columns[col].width`, y llama a `_reflow()`.
  - Lo usan `action_widen_column`, `action_narrow_column`, `on_mouse_move` y el setter `column_widths`.
  - Ninguno llama ya a `_load_data`, así que el cursor y el desplazamiento se conservan.
- `_show_value(-1, col)` usa `_render_column_label` en lugar de `_load_data`.

*Riesgo:* `_reflow` depende de que `update_cell` marque las dimensiones para recalcular, que es un detalle de Textual. Lo cubren tests que comprueban el ancho y la etiqueta renderizados (`render_line(0)`) y que `_load_data` no se llama. La tarea 1.2 repite la prueba con la versión instalada.

### D3. Backspace como Supr
En navegación, `Backspace` comparte rama con `Supr`: guarda el valor previo, vacía la celda, apunta la entrada de deshacer con `_push_undo` y repinta. Con la cabecera seleccionada, los dos vacían el nombre de la columna, también con deshacer.

### D4. Sin notificación de datos al mover el cursor
Se elimina `CsvGrid.watch_cursor_coordinate`: la barra de estado ya escucha `CellHighlighted`. `on_mount` deja de notificar, porque al abrir no hay cambios. Lo comprueba el test de la spec "Abrir no marca cambios".

### D5. Teclado común en `editing/text_keys.py`
Nueva clase `KeyboardTextArea(TextArea)` con:

- **Bindings:** la lista que hoy tiene `EditorTextArea`.
- **Acciones:**
  - `action_copy`, `action_cut` y `action_paste` con `pyperclip`;
  - `action_duplicate_selection_or_line`;
  - `action_cursor_page_up/down(select)`;
  - `action_request_close_tab`.
- **`_on_key`:** intercepta Escape (D1 de `editor-keyboard-ux`) y luego delega en `super()`.

Las dos vistas heredan de ella:

- **`EditorTextArea(KeyboardTextArea)`** conserva lo suyo: lenguaje, asistentes, pares y documento. Su `_on_key` trata Escape llamando a la base, y después ejecuta asistentes y pares.
- **`CsvRawEditor(KeyboardTextArea)`**:
  - pierde su lista propia de bindings;
  - fija `tab_behavior = "indent"` e `indent_type = "tabs"`, así que `Tab` inserta `\t` y no mueve el foco;
  - no tiene asistentes ni pares.

`text_keys.py` no importa widgets de la app. Queda en `editing/`, junto a `keys.py` y `text_utils.py`.

*Alternativa descartada:* que `CsvRawEditor` herede de `EditorTextArea`. Arrastraría `EditableDocument`, el estado sucio y los auto-pares, que en CSV estorban, sobre todo con las comillas.

### D6. Barra de estado de la cabecera
`csv_grid_status(rows, row, values, *, header=False)` produce `Rows: <n> | Header | <vista previa>` cuando `header=True`. `status_for` lo usa si `grid.header_column is not None`, con `content.header` como valores. La app añade `on_csv_grid_header_highlighted`, con la misma comprobación de pestaña activa.

## Risks / Trade-offs

- **`_reflow` y Textual (D2).** Se mitiga con los tests de renderizado. Si una versión futura rompe el truco, el plan B es volver a `_load_data` y restaurar el cursor y el desplazamiento después.
- **`Ctrl+D` en la vista de texto** pasa de borrar a duplicar, igual que en el editor. Lo cubre la spec.
- **`Tab` inserta `\t` también en ficheros con comas.** Lo eligió el usuario. El tabulador queda dentro del valor y se guarda entrecomillado si hace falta, sin romper el formato.
- **Refactor de `EditorTextArea` (D5).** El comportamiento no cambia. Lo cubren los tests existentes de `test_editor.py` y `test_editor_keyboard_ux.py`, y los recorridos.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
