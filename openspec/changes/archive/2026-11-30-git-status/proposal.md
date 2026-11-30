# Proposal

## Why

El usuario pidió ver el estado de git en el explorador, como en otros editores: qué ficheros están modificados y, en cada uno, el diff (`notes/tasklist.md` #14; `notes/analisis-2026-11-27.md` §10, punto 10). Es una funcionalidad grande, así que este change cubre lo de solo lectura (estado y diff). Las operaciones (commit, push, rollback, volver a commits anteriores) quedan para un change posterior.

## What Changes

- **Estado en el explorador.** Si la raíz está dentro de un repositorio git, cada fichero con cambios lleva una marca a la derecha de su nombre:
  - `M` (modificado), en amarillo;
  - `A` (añadido al índice), en verde;
  - `?` (sin seguimiento), en verde tenue;
  - `U` (en conflicto), en rojo;
  - `R` (renombrado), en azul.

  Las carpetas que contienen cambios llevan `•`.
- **Actualización.** El estado se calcula con `git status --porcelain` en segundo plano, al arrancar y cada 5 segundos. También se recalcula al guardar, crear, mover o borrar desde la app.
- **Diff del fichero actual.** El comando "git diff" de la paleta muestra en un diálogo desplazable el diff del fichero de la pestaña activa respecto a `HEAD`, coloreado. Un fichero sin seguimiento se muestra entero como añadido. Si no hay cambios, avisa con `No changes in a.md`. `Esc` cierra el diálogo.
- **Sin git, o fuera de un repositorio**, no hay marcas, y "git diff" avisa con `Not in a git repository`.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Usar el comando `git`** con `subprocess`, con tiempo límite y sin dependencias nuevas.
- **El diff en un diálogo y no en una pestaña**, porque no es un documento editable.
- **Partir #14**: primero leer el estado, después las operaciones.

### Fuera de alcance

- Commit, push, pull, rollback, volver a commits anteriores y ramas.
- Diff por líneas en el margen del editor.
- Respetar el estado de submódulos.

## Capabilities

### New Capabilities

- `git-integration`: estado de git en el explorador y diff del fichero actual.

### Modified Capabilities

_Ninguna._

## Impact

- **Código**:
  - módulo nuevo `src/vg_notebook/managers/git.py` (`repo_root`, `status`, `diff`);
  - `AsciiDirectoryTree.set_git_status` y `render_label`;
  - modal nuevo `ui/modals/diff_modal.py`;
  - `app.py`: worker periódico, refresco tras operaciones y comando "git diff".
- **Tests**: un fichero nuevo, `tests/test_git_status.py`, con repositorios reales en `tmp_path`. Se saltan si no hay `git`.
