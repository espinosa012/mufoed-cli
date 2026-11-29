# file-sync Specification

## Purpose

Define cómo reacciona la aplicación cuando un fichero abierto cambia o desaparece en disco por causas ajenas a ella.

## Requirements

### Requirement: Detectar cambios en disco
La aplicación SHALL comprobar periódicamente (cada 2 segundos) si los ficheros abiertos han cambiado en disco respecto a la última vez que los leyó o los guardó. Sus propios guardados MUST NOT contar como cambio externo.

#### Scenario: Guardar no dispara la detección
- **WHEN** el usuario guarda `a.md` y pasa el intervalo de comprobación
- **THEN** no hay aviso ni pregunta

### Requirement: Recargar sin cambios pendientes
Si un fichero abierto sin cambios sin guardar cambia en disco, su pestaña SHALL recargarse con el contenido nuevo, conservar el cursor (ajustado al nuevo texto) y avisar con `Reloaded <nombre> (changed on disk)`.

#### Scenario: Otro programa edita el fichero
- **WHEN** `a.md` está abierto sin cambios con el cursor en la línea 2 y otro programa reescribe el fichero con `nuevo\ntexto\nmás`
- **THEN** la pestaña muestra `nuevo\ntexto\nmás`, el cursor sigue en la línea 2 y aparece el aviso

### Requirement: Cambios en disco con cambios sin guardar
Si un fichero abierto con cambios sin guardar cambia en disco, la aplicación SHALL preguntar `<nombre> changed on disk. Reload and lose your changes?`. Con "Sí" SHALL recargarlo; con "No" SHALL conservar el texto y MUST NOT volver a preguntar hasta el siguiente cambio en disco.

#### Scenario: Conservar los cambios propios
- **WHEN** `a.md` tiene cambios sin guardar, cambia en disco y el usuario responde "No"
- **THEN** la pestaña conserva su texto, sigue marcada como sin guardar y no se vuelve a preguntar mientras el fichero no cambie otra vez

#### Scenario: Recargar y perder los cambios
- **WHEN** en esa situación el usuario responde "Sí"
- **THEN** la pestaña muestra el contenido del disco y ya no está marcada como sin guardar

### Requirement: Fichero borrado en disco
Si un fichero abierto desaparece del disco, la aplicación SHALL avisar una sola vez con `<nombre> was deleted on disk` y conservar la pestaña; guardar SHALL volver a crearlo.

#### Scenario: Borrado desde fuera
- **WHEN** otro programa borra `a.md` mientras está abierto
- **THEN** aparece el aviso una vez, la pestaña sigue abierta, y `Ctrl+S` vuelve a crear `a.md`
