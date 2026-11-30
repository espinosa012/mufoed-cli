# Design

## Context

- `refresh_git_status()` es un worker en hilo, exclusivo en el grupo `git`, que lee `git.status` y aplica las marcas con `call_from_thread`. Se ejecuta al arrancar, cada 5 s y tras guardar, crear, mover o borrar; también tras commit, push y pull.
- `_refresh_status()` escribe en `#status-bar` lo que devuelve `status_for(content)`, que puede ser un `str` o un `Text`.
- Las listas de la paleta usan providers ligados con `type()`, como `recent_files_provider`, y `OpenFileRequested`.

## Decisions

### D1. Rama
`git.branch_info(repo) -> BranchInfo | None` usa `git status --porcelain=v2 --branch --untracked-files=no`. `parse_branch(output)` lee las cabeceras:

- `# branch.oid <hash | (initial)>`;
- `# branch.head <nombre | (detached)>`;
- `# branch.ab +A -B`, que solo aparece si hay rama remota.

`BranchInfo(name: str | None, commit: str | None, ahead: int, behind: int)`. `name` es None en *detached HEAD*; `commit` es None sin commits.

### D2. Texto
`ui/status.py` añade `branch_status(info) -> str`:

- `git: main`, `git: main ↑2 ↓1`;
- `git: main (no commits)`;
- `git: (a1b2c3d)` en *detached HEAD*, con los 7 primeros caracteres del hash.

`_refresh_status` añade ` | ` y ese texto al estado de la pestaña, o lo muestra solo si no hay pestañas.

### D3. Refresco
El worker de `refresh_git_status` obtiene también `branch_info` y llama a `_show_git_status(marks, info)`. Si la información cambió, guarda `_git_branch` y llama a `_refresh_status()`.

### D4. "git changes"
`action_git_changes`:

1. Sin repositorio, avisa con `Not in a git repository`.
2. Obtiene `git.status(repo)` y se queda con los ficheros que existen. Si no queda ninguno, avisa con `No changes`.
3. Abre `CommandPalette(providers=[git_changes_provider(entries, repo)], placeholder="Changed files…")`, con las entradas ordenadas por ruta relativa.

El provider muestra `"<marca> <ruta relativa>"` y publica `OpenFileRequested(path)`, que la app ya atiende con `_open_file_in_tab` (si el fichero ya está abierto, activa su pestaña).

## Risks / Trade-offs

- **Una llamada más a git cada 5 s.** Es barata (`--untracked-files=no`) y va en el mismo hilo que el estado.
- **Los contadores dependen del último `fetch`.** No se hace `fetch` automático, porque usaría la red y podría pedir credenciales.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
