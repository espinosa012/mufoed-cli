# Design

## Context

- `managers/git.py` solo tiene consultas: `run_git` devuelve la salida o `None`, sin el error, con un límite de 5 s.
- La app conoce el repositorio (`_git_repo`) desde el arranque y refresca las marcas con `refresh_git_status()`.
- Para recargar una pestaña desde disco ya existe `_reload_tab(path, notify=)`, y para detectar cambios externos, `check_disk_changes()`.
- Los diálogos de varios pasos son workers (`_start_flow`) que esperan con `push_screen_wait`.

## Decisions

### D1. Ejecutar git con resultado y error
`git.run(args, cwd, *, timeout=GIT_TIMEOUT_SECONDS) -> GitResult` devuelve `GitResult(ok, output, error)`:

- `error` es el `stderr` recortado, o un texto propio si git no existe o se agota el tiempo;
- usa `stdin=DEVNULL` y el entorno con `GIT_TERMINAL_PROMPT=0`, para que git nunca se quede esperando credenciales;
- `run_git` pasa a apoyarse en `run`.

Operaciones:

- `commit_all(repo, message)`: `add -A`, luego `commit -m`, luego `rev-parse --short HEAD`. Devuelve el `GitResult` del commit, con el hash en `output`.
- `push(repo)` y `pull(repo)` (`pull --ff-only`), con `REMOTE_TIMEOUT_SECONDS = 60`.
- `discard(repo, path)`: `restore --source=HEAD --staged --worktree -- <ruta>`.
- `file_log(repo, path, limit=100) -> list[FileVersion]` usa `log --follow --name-only --format=<RS>%H<US>%h<US>%ad<US>%s --date=short`. `FileVersion(commit, short, date, subject, path)` guarda la ruta del fichero en ese commit, que cambia si hubo renombrados.
- `show_version(repo, version) -> str | None` usa `show <commit>:<ruta>`.

### D2. Commit
`action_git_commit` arranca el flujo `_commit_flow`:

1. Sin repositorio, avisa.
2. Si `git.status` está vacío, avisa con `Nothing to commit`.
3. Si hay documentos sucios, pregunta con `ConfirmModal`.
4. Pide el mensaje con `TextPromptModal` (nuevo: un `Input`, con `Esc` para cancelar; un mensaje vacío avisa y no cierra).
5. Ejecuta `commit_all` con `asyncio.to_thread`.
6. Avisa del resultado y llama a `refresh_git_status()`.

### D3. Push y pull
`action_git_push` y `action_git_pull` lanzan un worker en hilo, del grupo `git-remote` y exclusivo, que avisa con `Pushing…` / `Pulling…`, ejecuta la operación y vuelve con `call_from_thread`. El aviso es `Pushed` / `Pulled`, o el error de git con severidad `error`.

Tras un pull correcto, `refresh_git_status()` y `check_disk_changes()`: las pestañas limpias se recargan y las sucias preguntan, como ya hace la app.

### D4. Descartar
`action_git_discard` arranca un flujo:

1. Comprueba que hay repositorio, ruta, que el fichero tiene seguimiento (`is_tracked`) y que tiene cambios (`status`).
2. Pregunta con `ConfirmModal`.
3. Ejecuta `discard` y llama a `_reload_tab(path, notify=False)`.

Recargar evita que `check_disk_changes` pregunte después por una pestaña sucia: la app ha hecho el cambio y lo da por bueno.

### D5. Historial
`action_git_file_history` obtiene `file_log`; si está vacío, avisa. Si no, abre `CommandPalette(providers=[file_history_provider(path, versions)])`, donde cada entrada es `<hash> <fecha> <mensaje>`. Al elegir una, el provider publica `RestoreVersionRequested(path, version)`.

`on_restore_version_requested` arranca un flujo:

1. Pregunta con `ConfirmModal`.
2. Obtiene el texto con `show_version`.
3. Lo escribe con `atomic_write_text` (sin traducir finales de línea).
4. Recarga la pestaña y refresca las marcas.

## Risks / Trade-offs

- **Restaurar o descartar pierde lo que no estaba en un commit.** Por eso se confirma siempre, y el mensaje lo dice.
- **Push y pull dependen de la red.** Se ejecutan en un hilo con un límite de 60 s y sin pedir credenciales. Si el remoto las necesita y no hay un *credential helper*, fallan con el error de git.
- **Ficheros binarios** en el historial: `show` devuelve bytes que no son UTF-8 y la restauración falla con un aviso. El editor tampoco los abre.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
