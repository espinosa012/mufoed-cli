# Design

## Context

- `EditorTextArea` usa `tab_behavior="indent"`. En ese modo, `TextArea._on_key` (Textual 8) intercepta `escape` y llama a `self.screen.focus_next()`. `EditorTextArea._on_key` ejecuta los asistentes y los pares, y después delega en `super()._on_key`.
- `TextArea.BINDINGS` define `pageup` → `cursor_page_up` y `pagedown` → `cursor_page_down`, sin variante con selección. Las dos acciones calculan el destino con `self.navigator.get_location_at_y_offset(cursor, ±altura)`, desplazan la vista y llaman a `move_cursor(target)`.
- La barra de estado (`Static#status-bar`) solo se escribe en tres sitios: `_update_status_for_content` al activar una pestaña, `_update_csv_editor_status` al cambiar de vista con `Ctrl+,` y `_clear_csv_status`. Nada la refresca al mover el cursor. En la vista de texto del CSV se sigue calculando la fila de la tabla (`row = 0`).
- Mensajes que ya existen y suben hasta la app:
  - `TextArea.SelectionChanged` lo emite cualquier `TextArea` (`EditorTextArea` y `CsvRawEditor`) al mover el cursor o cambiar la selección.
  - `DataTable.CellHighlighted` lo emite `CsvGrid` (`cursor_type = "cell"`) al mover el cursor de celda. `CsvGrid` no lo detiene.
  - `DocumentStateChanged`, que ya maneja la app, llega al editar o al guardar con otro nombre.
- `EditorTextArea._on_cursor_move` y `watch_cursor_coordinate` son un gancho que nadie asigna.

## Goals / Non-Goals

**Goals**
- Escape con selección la quita; sin selección no hace nada; nunca mueve el foco.
- Shift+RePág/AvPág seleccionan.
- La barra de estado refleja siempre la pestaña activa, para texto, tabla CSV y vista de texto CSV.

**Non-Goals**
- Bindings de `CsvRawEditor` (van en `csv-grid-ux`).
- Más información en la barra (fin de línea, número de líneas, solo lectura).

## Decisions

### D1. Escape se intercepta en `EditorTextArea._on_key`
Antes de ejecutar los asistentes y también en modo de solo lectura: si `event.key == "escape"`, se detiene el evento (`stop` + `prevent_default`). Si hay selección, se hace `self.selection = Selection.cursor(self.selection.end)`. El extremo `end` es donde está el cursor, así que "el cursor sigue donde estaba". No se llama a `super()._on_key`.

*Alternativa descartada:* un `Binding("escape", ...)`. Textual decide el Escape del `TextArea` en `_on_key`, no con una binding, así que interceptarlo en el mismo sitio es el cambio mínimo y no depende del orden entre bindings y `_on_key`. La tarea 2.2 comprueba que Escape sigue cancelando los diálogos.

### D2. Acciones de página con parámetro `select`
`EditorTextArea` redefine `action_cursor_page_up(select: bool = False)` y `action_cursor_page_down(select: bool = False)` con la misma lógica que Textual, pero terminando en `move_cursor(target, select=select)`, y añade:

- `Binding("shift+pageup", "cursor_page_up(True)", priority=True)`
- `Binding("shift+pagedown", "cursor_page_down(True)", priority=True)`

Sigue el patrón de las bindings `shift+left` → `cursor_left(True)` que ya existen. Las teclas se añaden a `editing/keys.py` (`SHIFT_PAGE_UP`, `SHIFT_PAGE_DOWN`).

*Riesgo:* algunos terminales (Terminal.app, por defecto) usan Shift+RePág/AvPág para su propio historial y no envían la tecla. No se puede arreglar desde la app; se documenta en el README.

### D3. Texto de la barra como función pura
Se añade el módulo `ui/status.py` con:

- `text_status(line, column, language_label, selected) -> str` produce `Ln 12, Col 5 | Markdown | 4 selected`.
- `csv_grid_status(rows, row, values) -> Text` produce el formato actual de la tabla, con una vista previa de hasta 5 valores y 30 caracteres.
- `status_for(content) -> str | Text` decide según el tipo de contenido:
  - `EditorTextArea` → `text_status`, con la etiqueta de `support_for_language(editor.language).label`.
  - `CsvEditor` en vista de tabla → `csv_grid_status`.
  - `CsvEditor` en vista de texto → `text_status` sobre su `CsvRawEditor`, con `CSV`.
  - Si no hay contenido → `""`.

La línea y la columna salen de `cursor_location` + 1, y `selected` de `len(selected_text)`. La columna cuenta caracteres, no celdas de pantalla.

Se usan atributos públicos de `CsvEditor` (`current_view`, `grid`, `raw_editor`, `data`). Donde hoy la app lee atributos privados (`_grid`, `_current_view`), se añaden propiedades de solo lectura.

### D4. La app refresca la barra por mensajes
`VgNotebookApp._refresh_status()` escribe `status_for(self.tab_manager.get_current_content())`. Se llama:

- desde `on_text_area_selection_changed` y `on_data_table_cell_highlighted`, pero solo si el widget que envía el mensaje pertenece a la pestaña activa (comprobando que el contenido activo es ese widget o lo contiene, con `is_ancestor_of` / identidad);
- desde los sitios donde ya se actualizaba (activar pestaña, `TabbedContent.Cleared`);
- desde `on_descendant_focus`: al cambiar de vista, `CsvEditor` recompone y da el foco a la vista nueva, que no emite `SelectionChanged` ni `CellHighlighted`. El evento `DescendantFocus` sube hasta la app y cubre ese caso sin que el widget sepa nada de ella;
- desde `on_document_state_changed`, que cubre las ediciones y el cambio de lenguaje tras "guardar como".

Sustituye a `_update_status_for_content`, `_update_csv_editor_status` y `_clear_csv_status`.

Así los widgets siguen sin saber nada de la app, que es la regla de AGENTS.md.

### D5. Etiqueta del lenguaje en el registro
`LanguageSupport.label: str`, con estos valores:

| Lenguaje | Etiqueta |
|---|---|
| env | `Env` |
| markdown | `Markdown` |
| json | `JSON` |
| python | `Python` |
| toml | `TOML` |
| yaml | `YAML` |
| html | `HTML` |
| css | `CSS` |
| javascript | `JavaScript` |
| typescript | `TypeScript` |
| bash | `Shell` |
| sql | `SQL` |
| `PLAIN_TEXT` | `Plain text` |

Un test exige que todas las entradas tengan etiqueta. La interfaz de la app está en inglés (pie de atajos, diálogos), así que las etiquetas también.

### D6. Quitar el gancho muerto
Se eliminan `self._on_cursor_move` y `watch_cursor_coordinate` de `EditorTextArea`. Los sustituye `SelectionChanged`.

## Risks / Trade-offs

- **Perder la salida por Escape.** Quien usara Escape para salir del editor tendrá que usar `Alt+Tab`. Fue la elección del usuario, y el pie de atajos ya muestra `Alt+Tab`.
- **Coste de refrescar en cada movimiento**: es solo formatear una cadena y actualizar un `Static`, despreciable.
- **Duplicar 8 líneas de Textual (D2)**: si Textual cambia `cursor_page_*`, la copia se queda atrás. Lo cubren tests con un fichero de 200 líneas que comprueban que RePág/AvPág sin Shift se comportan igual que antes.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
