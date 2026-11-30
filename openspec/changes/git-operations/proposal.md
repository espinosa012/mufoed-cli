# Proposal

## Why

`git-status` cubrió la parte de solo lectura de #14 (`notes/tasklist.md`; `notes/analisis-2026-11-27.md` §10, punto 10): marcas en el explorador y diff. Faltan las operaciones que el usuario pidió: hacer commit, push y pull, deshacer los cambios de un fichero (rollback) y volver a versiones anteriores.

## What Changes

Comandos nuevos en la paleta, todos sobre el repositorio de la raíz del explorador:

- **"git commit"**: pide un mensaje y hace commit de todos los cambios (`git add -A` y `git commit`).
  - Si hay pestañas con cambios sin guardar, primero pregunta si se hace el commit de todos modos, porque git solo ve lo guardado.
  - Sin cambios, avisa con `Nothing to commit`.
  - Al terminar, avisa con `Committed <hash>: <mensaje>`.
- **"git push"** y **"git pull"**: se ejecutan en segundo plano y avisan del resultado. Si fallan, muestran el error de git.
  - El pull solo avanza la rama (`--ff-only`), nunca crea merges.
  - Después del pull, las pestañas abiertas se recargan como ante cualquier cambio externo.
  - Nunca piden credenciales en el terminal: si hacen falta, fallan con el error de git.
- **"git discard changes"** (rollback): devuelve el fichero de la pestaña activa a su versión de `HEAD`, tras confirmarlo, y recarga la pestaña.
- **"git file history"** (volver a versiones anteriores): lista los commits que tocaron el fichero activo, con hash, fecha y mensaje, siguiendo renombrados. Al elegir uno y confirmarlo, el fichero recupera esa versión en disco y la pestaña se recarga. El cambio queda como modificación sin commit, así que se ve con "git diff" y se puede deshacer con "git discard changes".

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Commit de todo** (`add -A`) en lugar de elegir ficheros: es lo habitual en un cuaderno de notas. Elegir ficheros queda fuera.
- **"Volver a commits anteriores" por fichero**, sin mover `HEAD` ni la rama: un checkout de un commit antiguo deja el repositorio en *detached HEAD*, lo que es fácil de estropear desde un editor.
- **Restaurar en disco con confirmación**, igual que "discard", para que funcione igual en texto y en CSV.
- **Pull solo con avance rápido**, para no dejar el repositorio a medio fusionar.

### Fuera de alcance

- Elegir qué ficheros entran en el commit, enmendar commits y firmarlos de forma interactiva.
- Ramas: crearlas, cambiar de rama y fusionar.
- Resolver conflictos.
- Hacer checkout de un commit completo (`HEAD` desacoplado) o reescribir la historia.
- Pedir usuario o contraseña para el remoto.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `git-integration`: añade commit, push, pull, descartar cambios y el historial del fichero.

## Impact

- **Código**:
  - `managers/git.py`: `GitResult`, `run`, `commit_all`, `push`, `pull`, `discard`, `file_log`, `show_version`;
  - modal nuevo `ui/modals/text_prompt_modal.py` para el mensaje del commit;
  - proveedor de paleta `FileHistoryProvider` y mensaje `RestoreVersionRequested` en `ui/commands.py`;
  - `app.py`: acciones y flujos.
- **Tests**: `tests/test_git_operations.py`, con repositorios reales y un remoto desnudo en `tmp_path`. Se saltan si no hay `git`.
