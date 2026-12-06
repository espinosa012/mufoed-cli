# Proposal

## Why

La tarea #14 (`notes/tasklist.md`; `notes/analisis-2026-11-27.md` §10, punto 10) pide ver el estado de git "al estilo de otras aplicaciones" y, entrando en cada fichero, "ver claramente el diff". Hoy solo hay un diff unificado en texto ("git diff") y el historial de un fichero sirve para restaurarlo, no para explorarlo. El usuario quiere, tomando como referencia la ventana *Git → Log* y el visor de diferencias de los editores de JetBrains:

- ver el historial del repositorio: qué autor hizo qué cambio, en qué commit, con ramas, etiquetas, merges y pull requests;
- ver el diff de un fichero en **pantalla partida** (versión anterior a la izquierda, nueva a la derecha, líneas alineadas y coloreadas).

## What Changes

- **Nuevo comando "git log"** (paleta): abre una pantalla completa con el historial del repositorio, al estilo de JetBrains:
  - tabla de commits, del más reciente al más antiguo, con el **grafo** de ramas (el de `git log --graph`, con sus colores), el mensaje, las **referencias** (`HEAD`, ramas locales y remotas, etiquetas), el **autor**, la fecha y el hash corto;
  - los **merges** se marcan y los **pull requests** se reconocen en los mensajes (`Merge pull request #12 from …` y los *squash* `… (#12)`), mostrando `PR #12`;
  - un **filtro** por texto (mensaje, autor, hash, referencia o número de PR), un conmutador **todas las ramas / rama actual** y otro **solo merges y PRs**;
  - un panel de **detalles** del commit seleccionado: hash completo, autor con su correo y fecha, *committer* si es otro, padres, referencias, mensaje completo y la **lista de ficheros cambiados** con su estado (`M A D R`);
  - una primera fila **"Local changes"** cuando hay cambios sin commit, con sus ficheros;
  - todo con teclado; `Esc` cierra.
- **Nuevo comando "git log (current file)"**: la misma pantalla limitada a los commits que tocaron el fichero activo, siguiendo renombrados.
- **Nuevo visor de diff a pantalla partida** (como el de JetBrains): versión antigua a la izquierda y nueva a la derecha, con números de línea, el fichero completo, las líneas alineadas (huecos en el lado que no tiene la línea), borradas, añadidas y modificadas en colores distintos, y lo que cambia dentro de una línea modificada resaltado. Se salta de un cambio al siguiente (`n`/`F7`) o al anterior (`p`/`Shift+F7`); un contador indica `cambio i/N`.
  - Se abre desde la lista de ficheros de un commit (padre → commit) o de "Local changes" (`HEAD` → disco).
- **BREAKING (comportamiento)**: el comando **"git diff"** deja de mostrar el diff unificado en un diálogo y abre el visor a pantalla partida del fichero activo, comparando `HEAD` con el **texto de la pestaña**, incluidos los cambios sin guardar. `DiffModal` se elimina.

### Decisiones tomadas sin preguntar

- **Pantalla completa, no pestaña**: el log y el diff son `ModalScreen` de pantalla completa. Las pestañas son documentos editables (`EditableDocument`) y estas vistas no lo son; así no cambia el modelo de pestañas, y `Esc` vuelve al editor.
- **PRs sin red**: se detectan en los mensajes de commit (formatos de GitHub). Consultar la API de GitHub/GitLab o `gh` queda fuera.
- **Todas las ramas por defecto** (como JetBrains), con un máximo de 1000 commits cargados.
- **Diff calculado con `difflib`** sobre los dos textos completos: no depende del formato de salida de git, sirve para el texto sin guardar de la pestaña y es fácil de probar.

### Fuera de alcance

- Consultar pull requests remotos (título, estado, revisores) o cualquier API de un servidor git.
- *Annotate* / *blame* línea a línea.
- Acciones sobre commits desde el log: checkout, cherry-pick, revert, reset, crear ramas o etiquetas.
- Editar en el visor de diff o aplicar/descartar trozos (*hunks*) sueltos.
- Cargar más de 1000 commits o paginar el log.
- Diff de ficheros binarios (se avisa con `Binary file`).

## Capabilities

### New Capabilities

- `git-history`: la pantalla de historial del repositorio y del fichero (commits, grafo, autores, referencias, merges, PRs, filtros, detalles y ficheros cambiados).
- `side-by-side-diff`: el visor de diferencias a pantalla partida y su navegación entre cambios.

### Modified Capabilities

- `git-integration`: el requisito "Diff del fichero actual" pasa a abrir el visor a pantalla partida con el texto de la pestaña.

## Impact

- **Código**:
  - `managers/git.py`: lectura del log con grafo (`parse_graph_log`, `log`), detalles de un commit (`commit_details`), ficheros cambiados de un commit y locales (`changed_files`, `local_changes`), texto de un fichero en una revisión (`show_file`), detección de PRs.
  - `editing/side_by_side.py` (nuevo, sin Textual): modelo alineado del diff.
  - `ui/screens/git_log_screen.py` y `ui/screens/diff_screen.py` (nuevos), `ui/widgets/side_by_side_view.py` (nuevo).
  - `theme/builder.py`: colores del diff a partir de la paleta.
  - `ui/commands.py` y `app.py`: comandos y acciones; se elimina `ui/modals/diff_modal.py`.
- **Tests**: `tests/test_git_log.py` y `tests/test_side_by_side_diff.py` (repos reales en `tmp_path`, se saltan sin `git`); se adaptan los de "git diff" en `tests/test_git_status.py`.
- **Docs**: `README.md` (comandos) y `AGENTS.md`.
