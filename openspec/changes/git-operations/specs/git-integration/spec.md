# Spec Delta

## ADDED Requirements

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
