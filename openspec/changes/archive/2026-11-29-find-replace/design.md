# Design

## Context

- `TextArea` (Textual 8) no tiene búsqueda. Sí tiene `document.lines`, `selection`, `replace(text, start, end)` (una edición, un paso de deshacer), `read_only` y `scroll_cursor_visible()`.
- `TextArea.BINDINGS` usa `ctrl+f` para `delete_word_right`. `Ctrl+H` llega como `backspace`: `_ansi_sequences.py` mapea `\x08` a `Keys.Backspace`.
- `VgNotebookApp.check_action` desactiva todos los atajos de la app mientras hay un `ModalScreen`. Las bindings con `priority=True` de la app ganan a las del widget con foco.
- La pestaña activa se obtiene con `tab_manager.get_current_content()`: es un `EditorTextArea` o un `CsvEditor`, este con `current_view`, `grid` y `raw_editor`.
- Regla de AGENTS.md: los widgets no acceden a atributos de la app. Pueden usar la API de Textual (`self.app.notify`).

## Goals / Non-Goals

**Goals**
- Buscar con avance y retroceso circulares, contador y mayúsculas opcionales.
- Reemplazar una o todas, con deshacer.
- Ir a línea o fila.

**Non-Goals**
- Resaltar todas las coincidencias.
- Expresiones regulares, "palabra completa" y búsqueda en varios ficheros o en la tabla CSV.

## Decisions

### D1. Motor puro en `editing/search.py`
- `find_matches(lines, query, *, case_sensitive) -> list[Match]`, donde `Match = tuple[Location, Location]`.
  - Busca línea a línea, ya que el campo de búsqueda es de una línea.
  - Usa `re.finditer(re.escape(query), line, flags)`, con `re.IGNORECASE` si no se distinguen mayúsculas. Así las posiciones son exactas, a diferencia de `lower()` / `casefold()`, que pueden cambiar la longitud del texto.
  - Las coincidencias no se solapan. Una consulta vacía devuelve `[]`.
- `match_at_or_after(matches, location) -> int | None` y `match_before(matches, location) -> int | None`, circulares, que devuelven un índice.
- `replace_all(lines, query, replacement, *, case_sensitive) -> tuple[str, int]` devuelve el texto nuevo, unido con `\n`, y el número de reemplazos.
- `parse_goto(raw) -> tuple[int, int | None] | None` acepta `N` o `N:M` (enteros ≥ 1, espacios alrededor) y devuelve `None` si no es válido.

### D2. `FindBar`, un widget que actúa sobre un `TextArea`
`ui/widgets/find_bar.py`: `FindBar(Horizontal)`, oculto por defecto con la clase `hidden` y acoplado abajo, encima de la barra de estado.

**Contenido:**
- `Input#find-input`;
- `Input#replace-input`, visible solo en modo reemplazo;
- `Static#find-count`;
- `Static#find-options`, que muestra `Aa` cuando se distinguen mayúsculas.

**API:**
- `open(target: TextArea, *, replace: bool)`: guarda el `target` y prerrellena la búsqueda con la selección si es de una línea. Fija el ancla en el inicio de la selección, se muestra, enfoca el campo que toca y busca.
- `close()`: se oculta, devuelve el foco al `target` y suelta la referencia.
- `is_open`, `target`.

**Comportamiento:**
- `Input.Changed` en la búsqueda recalcula las coincidencias y selecciona la primera en o tras el ancla.
- **Siguiente** (`Enter` en la búsqueda, `F3`): la primera en o tras el final de la selección, sin contar la actual. **Anterior** (`Shift+Enter`, `Shift+F3`): la que está antes del inicio de la selección. Las dos dan la vuelta.
- Seleccionar una coincidencia es `target.selection = Selection(start, end)` más `scroll_cursor_visible()`.
- El contador muestra `i/n`, donde `i` es la coincidencia seleccionada, o `No results` si no hay ninguna.
- **Reemplazar** (`Enter` en el campo de reemplazo): si la selección es una coincidencia, la sustituye con `target.replace(...)`, recalcula y selecciona la siguiente desde el final de lo insertado. Si no lo es, solo avanza.
- **Reemplazar todas** (`Alt+A`): llama a `replace_all` y después a `target.replace(texto, (0, 0), document.end)`, que es una sola edición. Recoloca el cursor donde estaba, ajustado al texto nuevo, y avisa con `N replaced`.
- Si `target.read_only`, reemplazar no hace nada y avisa con `This file is read-only`.
- **Teclas** en `on_key` de la barra:
  - `Esc` cierra.
  - `Tab` / `Shift+Tab` alternan los dos campos, o no hacen nada sin reemplazo, para que el foco no salga de la barra.
  - `Alt+C` alterna mayúsculas y vuelve a buscar.
  - `Alt+A` reemplaza todas.
  - `F3` / `Shift+F3` / `Shift+Enter` van a la siguiente o la anterior.

La barra conoce un `TextArea`, no la app. Funciona en una `App` vacía y lo prueban los tests.

### D3. La app abre, dirige y cierra la barra
- **Bindings** con `priority=True`, que se desactivan en los diálogos (`_APP_SHORTCUT_ACTIONS`):
  - `ctrl+f` → `find`;
  - `ctrl+r` → `replace`;
  - `ctrl+g` → `go_to_line`.
- **`_search_target()`**:
  - un `EditorTextArea` es su propio objetivo;
  - un `CsvEditor` en vista de texto usa su `raw_editor`;
  - en la tabla CSV avisa con `Switch to the text view (Ctrl+,) to search` y devuelve `None`;
  - sin pestañas devuelve `None`.
- **Cerrar.** La barra se cierra al activar otra pestaña y en `on_descendant_focus`, cuando el foco pasa a un widget dentro de `#main-tabs` que no es su objetivo. Eso ocurre al cambiar de vista del CSV, porque la vista nueva recibe el foco. El foco dentro de la barra no la cierra. Tampoco la cierra la barra lateral: con `Alt+Tab` se puede volver.
- **Comandos de la paleta** "find", "replace" y "go to line", siguiendo el patrón de `SaveAsCommandProvider`, en un único `EditorCommandProvider`.

### D4. Ir a línea con `GotoLineModal(ModalScreen[tuple[int, int | None] | None])`
- Muestra `Go to line (1-<máximo>)` y, para el editor, acepta `N` o `N:M`.
- `submit` usa `parse_goto`. Si el valor no es válido o `N > máximo`, muestra el error en `Static#goto-error` y no cierra.
- `Esc` devuelve `None`.
- La app lo abre con `push_screen(modal, callback)` porque es un diálogo de un paso:
  - **Texto:** `cursor_location = (N-1, min(M-1, len(línea)))`, más `scroll_cursor_visible()`. Sin `M`, la columna es 0.
  - **Tabla CSV:** `cursor_coordinate = (N-1, columna actual)`. El máximo es el número de filas y la columna se ignora.

### D5. Barras abajo sin acoplar (B22)
`#status-bar` deja de estar acoplada con `dock: bottom` y `FindBar` no se acopla. El contenedor principal pasa a ser `Horizontal#workspace` con `height: 1fr`. Debajo quedan, en el flujo vertical de la pantalla, la barra de búsqueda (si está abierta) y la barra de estado. Al final va el `Footer`, que sigue acoplado y por eso reserva su propia fila.

Un test renderiza la pantalla y comprueba las regiones y el texto de las últimas filas.

## Risks / Trade-offs

- **`Ctrl+F` deja de borrar una palabra.** Quedan `Ctrl+Supr` y `Alt+Supr`. Se documenta.
- **`Shift+Enter`** solo llega distinta de `Enter` en terminales con el protocolo kitty. `Shift+F3` funciona en todos.
- **Reemplazar todas reescribe el documento entero**, pero es una sola edición: el resaltado se recalcula una vez y un `Ctrl+Z` lo deshace.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
