# git-integration Specification

## Purpose

Define cómo muestra la aplicación el estado de git de los ficheros del proyecto y el diff del fichero que se está editando.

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
