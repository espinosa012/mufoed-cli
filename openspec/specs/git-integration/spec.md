# git-integration Specification

## Purpose

Define cómo muestra la aplicación el estado de git de los ficheros del proyecto, el diff del fichero que se está editando, la rama activa y la lista de ficheros cambiados, y las operaciones de git disponibles desde la paleta: commit, push, pull, descartar cambios y volver a versiones anteriores de un fichero.

## Requirements

### Requirement: Estado de git en el explorador
Si la raíz del explorador está dentro de un repositorio git, el explorador SHALL marcar cada fichero con cambios: `M` modificado, `A` añadido al índice, `?` sin seguimiento, `U` en conflicto y `R` renombrado. Las carpetas que contienen cambios SHALL marcarse con `•`. El estado SHALL actualizarse al arrancar, cada 5 segundos y tras guardar, crear, mover o borrar desde la app. Fuera de un repositorio, o sin `git`, MUST NOT mostrarse marcas.

#### Scenario: Fichero modificado
- **WHEN** `notas/plan.md` está versionado y se modifica
- **THEN** el explorador muestra `plan.md M` y `notas •`

#### Scenario: Fichero nuevo
- **WHEN** se crea `idea.md` sin añadirlo a git
- **THEN** el explorador muestra `idea.md ?`

#### Scenario: Sin repositorio
- **WHEN** la raíz no está en un repositorio git
- **THEN** el explorador no muestra marcas

### Requirement: Diff del fichero actual
El comando "git diff" SHALL abrir el visor de diff a pantalla partida del fichero de la pestaña activa, con la versión de `HEAD` a la izquierda y el texto de la pestaña a la derecha, incluidos los cambios sin guardar; un fichero sin seguimiento SHALL mostrarse entero como añadido. Sin cambios SHALL avisar con `No changes in <nombre>`; fuera de un repositorio, con `Not in a git repository`. `Esc` SHALL cerrar el visor.

#### Scenario: Ver el diff
- **WHEN** `plan.md` tiene una línea cambiada y el usuario elige "git diff" con su pestaña activa
- **THEN** se abre el visor con la línea antigua a la izquierda y la nueva a la derecha, marcadas como modificadas

#### Scenario: Cambios sin guardar
- **WHEN** el usuario cambia `dos` por `DOS` en la pestaña de `plan.md` sin guardar y elige "git diff"
- **THEN** el visor muestra `DOS` a la derecha

#### Scenario: Sin cambios
- **WHEN** el fichero activo no tiene cambios
- **THEN** aparece `No changes in plan.md` y no se abre ningún visor

### Requirement: Commit de todos los cambios
El comando "git commit" SHALL pedir un mensaje y hacer commit de todos los cambios del repositorio (`git add -A` y `git commit`). Si alguna pestaña tiene cambios sin guardar, SHALL preguntar antes si continuar. Un mensaje vacío o `Esc` SHALL cancelar. Sin cambios SHALL avisar con `Nothing to commit`; si git falla, SHALL mostrar su error. Tras el commit SHALL avisar con `Committed <hash corto>: <mensaje>` y refrescar las marcas.

#### Scenario: Commit
- **WHEN** `plan.md` está modificado y guardado, y el usuario elige "git commit" y escribe `notas de hoy`
- **THEN** se crea un commit con ese mensaje que incluye `plan.md`, aparece `Committed <hash>: notas de hoy` y el explorador deja de marcar `plan.md`

#### Scenario: Pestaña sin guardar
- **WHEN** hay una pestaña con cambios sin guardar y el usuario elige "git commit"
- **THEN** la app pregunta si hacer el commit de todos modos, y si responde que no, no se crea ningún commit

#### Scenario: Nada que confirmar
- **WHEN** el repositorio no tiene cambios y el usuario elige "git commit"
- **THEN** aparece `Nothing to commit` y no se pide mensaje

### Requirement: Push y pull
Los comandos "git push" y "git pull" SHALL ejecutarse en segundo plano, sin bloquear el editor, y avisar del resultado. El pull SHALL usar solo avance rápido (`--ff-only`). Ninguno SHALL pedir credenciales en el terminal. Tras un pull, las pestañas SHALL recargarse como ante cualquier cambio en disco. Si git falla, SHALL mostrarse su error.

#### Scenario: Push
- **WHEN** hay un commit local y el usuario elige "git push"
- **THEN** el commit llega al remoto y aparece `Pushed`

#### Scenario: Pull
- **WHEN** el remoto tiene un commit nuevo que cambia `plan.md`, abierto sin cambios, y el usuario elige "git pull"
- **THEN** aparece `Pulled` y la pestaña muestra el contenido nuevo

#### Scenario: Error del remoto
- **WHEN** el repositorio no tiene remoto y el usuario elige "git push"
- **THEN** aparece un aviso de error con el mensaje de git

### Requirement: Descartar los cambios de un fichero
El comando "git discard changes" SHALL devolver el fichero de la pestaña activa a su versión de `HEAD`, tras confirmarlo, y recargar la pestaña. Un fichero sin seguimiento SHALL avisar con `<nombre> is not tracked by git`; sin cambios, con `No changes in <nombre>`.

#### Scenario: Descartar
- **WHEN** `plan.md` tiene cambios guardados y el usuario elige "git discard changes" y confirma
- **THEN** `plan.md` vuelve al contenido de `HEAD` en disco y en la pestaña

#### Scenario: Cancelar
- **WHEN** el usuario responde que no a la confirmación
- **THEN** el fichero no cambia

### Requirement: Volver a una versión anterior del fichero
El comando "git file history" SHALL listar los commits que tocaron el fichero activo, del más reciente al más antiguo, con hash corto, fecha y mensaje, siguiendo renombrados. Al elegir uno y confirmarlo, el fichero SHALL tomar en disco el contenido de esa versión y la pestaña SHALL recargarse; `HEAD` y la rama MUST NOT cambiar. Sin historial SHALL avisar con `No history for <nombre>`.

#### Scenario: Restaurar una versión
- **WHEN** `plan.md` tiene dos commits y el usuario elige el más antiguo en "git file history" y confirma
- **THEN** `plan.md` tiene en disco y en la pestaña el contenido de ese commit, y el explorador lo marca como modificado

#### Scenario: Fichero sin historial
- **WHEN** el fichero activo no tiene commits
- **THEN** aparece `No history for idea.md`

### Requirement: Rama activa en la barra de estado
Dentro de un repositorio, la barra de estado SHALL terminar con `git: <rama>`, seguido de `↑N` si la rama tiene N commits por delante de su rama remota y de `↓M` si tiene M por detrás. Sin commits SHALL mostrar `(no commits)` tras el nombre; en *detached HEAD*, el hash corto entre paréntesis. SHALL actualizarse junto con las marcas del explorador y mostrarse aunque no haya pestañas. Fuera de un repositorio MUST NOT mostrarse.

#### Scenario: Rama con commits por subir
- **WHEN** la rama `main` tiene 2 commits que no están en `origin/main`
- **THEN** la barra de estado termina con `git: main ↑2`

#### Scenario: Tras un commit
- **WHEN** la rama está al día con el remoto y el usuario hace "git commit"
- **THEN** la barra pasa de `git: main` a `git: main ↑1`

#### Scenario: Sin repositorio
- **WHEN** la raíz no está en un repositorio git
- **THEN** la barra de estado no muestra `git:`

### Requirement: Lista de ficheros cambiados
El comando "git changes" SHALL listar en la paleta los ficheros cambiados del repositorio que existen en disco, cada uno con su marca y su ruta relativa (`M notas/plan.md`), y permitir filtrarlos escribiendo. Elegir uno SHALL abrirlo, o activar su pestaña si ya estaba abierto. Sin cambios SHALL avisar con `No changes`; fuera de un repositorio, con `Not in a git repository`.

#### Scenario: Abrir un fichero cambiado
- **WHEN** `notas/plan.md` está modificado y el usuario elige "git changes" y luego `M notas/plan.md`
- **THEN** `plan.md` se abre en una pestaña

#### Scenario: Sin cambios
- **WHEN** el repositorio no tiene cambios y el usuario elige "git changes"
- **THEN** aparece `No changes` y no se abre la lista
