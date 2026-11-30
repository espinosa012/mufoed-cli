# Design

## Context

- `AsciiDirectoryTree(DirectoryTree)` pinta cada nodo con `render_label(node, base_style, style)`, que es público y se puede sobrescribir. Los widgets no conocen la app: reciben datos y publican mensajes.
- La app ya tiene intervalos (`check_disk_changes`, `autosave`) y refresca el explorador con `_refresh_sidebar()` tras guardar, crear, mover y borrar.
- Los modales devuelven su resultado con `dismiss`, y en los diálogos de un paso se usa `push_screen(modal, callback)`.

## Decisions

### D1. `managers/git.py` sin Textual
- `run_git(args, cwd) -> str | None`: `subprocess.run(["git", *args], cwd, capture_output, text, timeout=5)`. Devuelve `None` si `git` no existe, si falla o si se agota el tiempo.
- `repo_root(path) -> Path | None` usa `git rev-parse --show-toplevel`.
- `status(repo) -> dict[Path, str]` usa `git status --porcelain=v1 -z --untracked-files=all`. Cada entrada `XY ruta` se traduce a una letra:
  - `U` si `X` o `Y` es `U`, o en los conflictos `AA` y `DD`;
  - `?` para `??`;
  - `R` si `X` es `R` (la entrada siguiente es la ruta origen y se salta);
  - `A` si `X` es `A`;
  - `M` en el resto con `M` en `X` o `Y`;
  - los borrados (`D`) se ignoran, porque no están en disco.

  Las claves son rutas absolutas.
- `diff(repo, path) -> str` usa `git diff HEAD -- <ruta>`. Si el fichero no tiene seguimiento, usa `git diff --no-index -- /dev/null <ruta>`, que termina con código 1 cuando hay diferencias y se trata como éxito.

### D2. Marcas en el árbol
- `AsciiDirectoryTree.set_git_status(mapping)` guarda el estado y calcula `_git_dirs`: el conjunto de ancestros de cada ruta, hasta la raíz sin incluirla. Después llama a `refresh()`. Si el estado no cambia, no hace nada.
- `render_label` añade ` X` con el estilo de cada letra a los ficheros con estado, y ` •` en tenue a las carpetas de `_git_dirs`.
- Estilos: `M` amarillo, `A` verde, `?` verde tenue, `U` rojo, `R` azul.

### D3. Refresco desde la app
- `on_mount` calcula `repo_root(self._root_dir)` una vez. Si hay repositorio, lanza `refresh_git_status()` y `set_interval(5, refresh_git_status)`.
- `refresh_git_status()` lanza un worker en hilo, exclusivo en el grupo `git`, que llama a `git.status` y aplica el resultado con `call_from_thread(sidebar.set_git_status, ...)`.
- `_refresh_sidebar()` también llama a `refresh_git_status()`, y lo mismo `_save_content` tras guardar.

### D4. Diálogo de diff
`ui/modals/diff_modal.py` define `DiffModal(ModalScreen[None])`: un `VerticalScroll` con un `Static(Syntax(texto, "diff"))` y el título `Diff: <ruta relativa>`. `Esc` hace `dismiss(None)`.

`action_git_diff` funciona así:

1. Sin repositorio, avisa.
2. Sin pestaña con ruta, avisa con `No file to diff`.
3. Pide `git.diff`.
4. Si el texto está vacío, avisa con `No changes in …`; si no, abre el diálogo.

`EditorCommandProvider` añade "git diff".

## Risks / Trade-offs

- **`git status` en repositorios enormes** puede tardar. Corre en un hilo, con un tiempo límite de 5 s y como mucho uno a la vez.
- **Los ficheros con cambios en el editor pero sin guardar** no aparecen como modificados hasta que se guardan, porque git solo ve el disco. Es lo esperado.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
