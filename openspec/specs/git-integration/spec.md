# git-integration Specification

## Purpose

Define cómo muestra la aplicación el estado de git de los ficheros del proyecto y el diff del fichero que se está editando, y las operaciones de git disponibles desde la paleta: commit, push, pull, descartar cambios y volver a versiones anteriores de un fichero.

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
El comando "git diff" SHALL mostrar en un diálogo desplazable y coloreado el diff del fichero de la pestaña activa respecto a `HEAD`; un fichero sin seguimiento SHALL mostrarse entero como añadido. Sin cambios SHALL avisar con `No changes in <nombre>`; fuera de un repositorio, con `Not in a git repository`. `Esc` SHALL cerrar el diálogo.

#### Scenario: Ver el diff
- **WHEN** `plan.md` tiene una línea cambiada y el usuario elige "git diff" con su pestaña activa
- **THEN** aparece un diálogo con la línea antigua precedida de `-` y la nueva de `+`

#### Scenario: Sin cambios
- **WHEN** el fichero activo no tiene cambios
- **THEN** aparece `No changes in plan.md` y no se abre ningún diálogo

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
