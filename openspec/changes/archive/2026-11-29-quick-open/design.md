# Design

## Context

- `CommandPalette(providers=..., placeholder=...)` de Textual 8 acepta una lista de clases `Provider`. Cada proveedor implementa `startup()`, `discover()` (sin texto) y `search(query)` (con `self.matcher(query)` difuso). Es un `SystemModalScreen`, así que `check_action` ya desactiva los atajos de la app mientras está abierto.
- La app abre ficheros con `_open_file_in_tab(path)`. Ese método ya enfoca la pestaña si el fichero está abierto (`TabManager`). La raíz del explorador es `_root_dir`.
- Los comandos existentes lanzan acciones por nombre (`app.run_action`) para no depender de la clase de la app.

## Goals / Non-Goals

**Goals**
- Abrir cualquier fichero del proyecto en pocas teclas.
- Que la lista excluya carpetas ruidosas y sea segura ante enlaces simbólicos.

**Non-Goals**
- Recientes, `.gitignore` y filtrado del árbol.

## Decisions

### D1. `FileManager.list_project_files(root, *, limit=20000) -> list[Path]`
- Usa `os.walk(root, followlinks=False)`.
- Poda en el sitio las carpetas cuyo nombre empieza por `.` o está en `{"__pycache__", "node_modules"}`.
- Devuelve rutas absolutas ordenadas por su ruta relativa en minúsculas. Para al llegar a `limit`.
- Es estático y no importa widgets, igual que el resto de `FileManager`.

### D2. Proveedor con la raíz fijada: `file_open_provider(root) -> type[Provider]`
Textual instancia los proveedores por su clase, así que la raíz se fija en una subclase creada por la función. Así el proveedor no lee atributos de la app.

- `startup()` llama a `list_project_files` en un hilo (`asyncio.to_thread`).
- `discover()` lista los primeros 200 ficheros.
- `search()` puntúa con `matcher.match(ruta_relativa)`.
- Cada hit, al elegirse, hace `self.app.post_message(OpenFileRequested(path))`.

### D3. Mensaje `OpenFileRequested(path)`
- Vive en `ui/commands.py`.
- La app lo maneja en `on_open_file_requested`, que llama a `_open_file_in_tab(path)`.
- `action_quick_open` hace `push_screen(CommandPalette(providers=[file_open_provider(self._root_dir)], placeholder="Open file…"))`.
- La binding `ctrl+o` tiene `priority=True`.
- `EditorCommandProvider` añade "open file" → `quick_open`.

## Risks / Trade-offs

- **Proyectos enormes.** El límite de 20 000 ficheros y el listado en un hilo evitan bloquear la interfaz, aunque pueden faltar ficheros. Se acepta por ahora; `.gitignore` queda para más adelante.
- **El listado se calcula cada vez que se abre la paleta**, así que siempre está al día. En proyectos normales cuesta milisegundos.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
