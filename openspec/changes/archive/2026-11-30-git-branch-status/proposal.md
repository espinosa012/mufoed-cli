# Proposal

## Why

Con `git-status` y `git-operations` se ven los cambios fichero a fichero, pero falta el contexto del repositorio:

- No se ve en qué rama se está trabajando.
- No se ve si hay commits pendientes de subir o de bajar, algo necesario antes de usar "git push" o "git pull".
- No hay una vista que reúna todos los ficheros cambiados: las marcas están repartidas por el árbol del explorador.

Completa el punto 10 de §10 del análisis (`notes/analisis-2026-11-27.md`) y #14 de `notes/tasklist.md`.

## What Changes

- **Rama en la barra de estado.** Dentro de un repositorio, la barra de estado termina con `git: <rama>`:
  - Con los commits pendientes respecto a la rama remota: `↑N` por delante y `↓M` por detrás, por ejemplo `git: main ↑2 ↓1`.
  - Sin commits, se muestra `git: main (no commits)`.
  - En *detached HEAD*, se muestra el hash corto entre paréntesis, por ejemplo `git: (a1b2c3d)`.
  - La barra se actualiza a la vez que las marcas del explorador: al arrancar, cada 5 s y tras guardar, hacer commit, push o pull.
  - También se ve sin pestañas abiertas.
- **Comando "git changes".** Abre en la paleta la lista de ficheros cambiados del repositorio, cada uno con su marca y su ruta relativa (`M notas/plan.md`), y permite filtrarla escribiendo. Al elegir uno, se abre en su pestaña. Sin cambios, avisa con `No changes`.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **La rama en la barra de estado**, no en el título del explorador: la barra ya es el sitio del estado.
- **Usar `git status --porcelain=v2 --branch`**, que da en una sola llamada la rama, el commit y los contadores de por delante y por detrás.
- **"git changes" en la paleta**, con el mismo patrón que "open recent", en lugar de un panel nuevo.

### Fuera de alcance

- Cambiar de rama, crear ramas o listarlas.
- Incluir en la lista los ficheros borrados, que no se pueden abrir.
- Hacer `fetch` automático: los contadores reflejan lo último que git sabe del remoto.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `git-integration`: añade la rama en la barra de estado y la lista de cambios.

## Impact

- **Código**:
  - `managers/git.py`: `BranchInfo`, `parse_branch`, `branch_info`;
  - `ui/status.py`: `branch_status`;
  - `app.py`: el worker de git también lee la rama, `_refresh_status` la añade y nueva `action_git_changes`;
  - `ui/commands.py`: `GitChangesProvider` y comando "git changes".
- **Tests**: `tests/test_git_branch.py`, y la lista de comandos de la paleta en `test_find_replace.py`.
