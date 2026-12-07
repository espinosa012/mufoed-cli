# Design

## Context

- `managers/git.py` ya ejecuta git con `run` / `run_git` (sin Textual, 5 s de límite, bytes decodificados a mano) y tiene `file_log` / `parse_log` con separadores `\x1e` / `\x1f`.
- "git diff" usa `DiffModal`, un `Static` con `rich.syntax.Syntax(diff)`; los tests de `test_git_status.py::TestDiffDialog` leen `screen.text`.
- Las pestañas solo admiten `EditableDocument` (`EditorTabPane.editor`). `check_action` desactiva los atajos de la app mientras hay un `ModalScreen` encima.
- Colores: la paleta (`ThemeLoader.palette()`, `#rrggbb`) y el precedente `load_explorer_styles()` en `theme/builder.py`.
- Textual 8.2: `DataTable` admite filas de varias líneas (`add_row(..., height=n)`); `ScrollView` con *Line API* (`render_line`) pinta solo las líneas visibles.

## Goals / Non-Goals

**Goals:**
- Que el log y el diff funcionen en una `App` vacía (como el resto de widgets) y que su lógica (parseo, alineado) se pruebe sin Textual.
- Respuesta fluida con 1000 commits y ficheros de miles de líneas.

**Non-Goals:**
- Reutilizar `TextArea` para el diff (no permite fondos por línea ni dos columnas sincronizadas).
- Resaltado de sintaxis dentro del diff (solo colores de cambio).

## Decisions

### 1. Grafo dibujado por git
`git log --graph --color=always --date-order --format=<RS>%H<US>%h<US>%P<US>%an<US>%ae<US>%ad<US>%cn<US>%D<US>%s --date=format:%Y-%m-%d %H:%M -n1000 [--all]`. Cada línea con `RS` es un commit: lo anterior a `RS` es el prefijo del grafo (ANSI → `rich.text.Text.from_ansi`); las líneas sin `RS` son conectores y se añaden al commit anterior (fila de varias líneas en `DataTable`, con el asunto en la primera línea, alineado con `*`).
- *Alternativa*: calcular el grafo a partir de `%P` (como JetBrains). Más bonito pero mucho código; git ya lo resuelve y sus colores siguen al terminal.
- El ANSI solo afecta al grafo porque el formato no pide colores; los campos se limpian igualmente de secuencias ANSI.

### 2. Modelo puro en `managers/git.py`
- `LogEntry(commit, short, parents, author, email, date, committer, refs, subject, graph: list[str])` con propiedades `is_merge` y `pull_request` (regex `^Merge pull request #(\d+)` y `\(#(\d+)\)\s*$`).
- `parse_graph_log(output) -> list[LogEntry]`, `log(repo, *, all_branches, path=None, limit=1000)`; con `path` usa `--follow` (git no permite `--graph` con `--follow`, así que para un fichero no hay grafo).
- `CommitDetails(entry fields + body, committer_email, committer_date)` vía `git show -s --format=...`.
- `ChangedFile(status, path, old_path)`; `changed_files(repo, commit, parent)` con `git diff-tree -r -M -z --name-status` (padre → commit, o `--root` sin padre); `local_changes(repo)` desde `git status --porcelain=v1 -z --untracked-files=all` **incluidos los borrados** (`parse_changes`).
- `show_file(repo, rev, path) -> bytes | None` (`git show rev:path`, sin decodificar) y `decode_text(bytes) -> str | None` (None si hay `\0` o no es UTF-8). `run` gana un modo binario interno (`run_bytes`).

### 3. Alineado con `difflib` en `editing/side_by_side.py`
`build_rows(old: str, new: str) -> SideBySide(rows, changes)`. `SequenceMatcher(None, a, b)` sobre líneas; `equal` → filas enfrentadas; `delete`/`insert` → filas con hueco; `replace` → empareja línea a línea (`modified`, con tramos cambiados por un segundo `SequenceMatcher` de caracteres si la línea mide < 2000) y el resto como borradas/añadidas. `changes` = índice de la primera fila de cada bloque contiguo no igual.
- *Alternativa*: parsear `git diff -U<n>`. Exige ficheros en disco o temporales para el texto sin guardar de la pestaña y depende del formato de salida; `difflib` cubre los tres casos (commit, local, pestaña) con la misma función.

### 4. `SideBySideView(ScrollView)` con Line API
Un único widget con `virtual_size = (ancho + desborde horizontal, len(rows))`; `render_line(y)` construye la fila `rows[scroll_y + y]` partida en dos mitades: `número | texto` + separador `│` + `número | texto`. El desplazamiento horizontal se aplica dentro de cada mitad (mismo `scroll_x` en las dos). Tabs → 4 espacios, caracteres de control → `·`. Bindings: `n`/`f7`, `p`/`shift+f7`; el resto de scroll lo dan los bindings de `ScrollView`. Mensaje `ChangeChanged(index, total)` para que la pantalla actualice la cabecera.
- Así las dos columnas nunca se desincronizan (es un solo widget) y el coste es O(alto de pantalla) por repintado.

### 5. Pantallas
- `ui/screens/diff_screen.py` `DiffScreen(ModalScreen[None])` a pantalla completa: cabecera (`ruta`, etiquetas izquierda/derecha, `change i/N`), `SideBySideView`, barra de ayuda. Recibe los dos textos ya leídos (o `None` → `Binary file`).
- `ui/screens/git_log_screen.py` `GitLogScreen(ModalScreen[None])`: recibe `repo`, `path | None` y un *loader* inyectable; carga en un *thread worker* (`group="git-log"`), compone `Input` (filtro), `DataTable` (cursor de fila) y panel derecho (`Static` de detalles en `VerticalScroll` + `OptionList` de ficheros). Los detalles y ficheros se piden en un worker `exclusive` al cambiar la fila (debounce 0.1 s). `Enter` en un fichero lee las dos versiones en un worker y hace `push_screen(DiffScreen(...))`.
- No acceden a `MufoedCliApp`: solo a `managers.git` y a sus parámetros, así funcionan en una `App` vacía.
- Fila especial `Local changes` con clave `"local"`.
- *Alternativa*: pestaña nueva. Rechazada: las pestañas son documentos editables (ver proposal, decisiones).

### 6. Colores
`theme/builder.py` `load_diff_styles() -> DiffStyles(deleted, inserted, modified, deleted_word, inserted_word, gap, line_number, refs, pr, merge)`. Fondos = mezcla de `red` / `green` / `cyan` con `background` (≈25 % y ≈50 % para los tramos), huecos con `current_line`, números con `comment`. Mezcla con `rich.color.Color` → `blend_rgb`.

### 7. "git diff" en la app
`action_git_diff`: sin fichero / fuera de repo igual que hoy; texto izquierdo = `HEAD:<ruta>` (vacío si no está seguido), derecho = `document.text_to_save()`; si son iguales → `No changes in <nombre>`; si no → `DiffScreen`. Se borra `DiffModal` y su export.

## Risks / Trade-offs

- [`difflib` es O(n·m) en el peor caso] → `autojunk` activo y comparación de caracteres solo en líneas < 2000; ficheros > 2 MiB de cualquier lado se muestran sin comparar con aviso `File too large to compare`.
- [`--graph` con 1000 commits y `--all` en repos grandes puede tardar] → se ejecuta en un thread con `REMOTE_TIMEOUT_SECONDS`; mientras, la tabla muestra `Loading…`.
- [El filtro con grafo deja líneas del grafo sueltas] → mientras hay filtro activo, la columna del grafo se oculta (solo `*`/`o` no tiene sentido fuera de contexto).
- [Colores ANSI de git dependen de `color.graph` del usuario] → aceptable; es lo que ve en su terminal.

## Migration Plan

Sin datos persistentes. `DiffModal` desaparece; ningún usuario lo instancia fuera de la app.
