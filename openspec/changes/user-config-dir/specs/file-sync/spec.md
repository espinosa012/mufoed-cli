## MODIFIED Requirements

### Requirement: Copias de respaldo de lo no guardado
Cada 5 segundos, la app SHALL copiar en la carpeta `backups/` del directorio de configuración del usuario (el mismo que contiene `config.json`) el texto de cada pestaña con cambios sin guardar, también las sin título, salvo las de solo lectura. MUST NOT escribir copias en la carpeta de trabajo. La copia de una pestaña SHALL borrarse cuando deja de tener cambios o se cierra. Al salir con `Ctrl+Q` SHALL borrarse todas las copias de la instancia. Una copia MUST NOT escribir nunca en el fichero original.

#### Scenario: Copia de un cambio sin guardar
- **WHEN** el usuario escribe en `plan.md` sin guardar y pasan 5 segundos
- **THEN** hay una copia con el texto nuevo en `backups/` del directorio de configuración, `plan.md` no cambia en disco y la carpeta de trabajo no tiene `.mufoed-cli-backups/`

#### Scenario: Guardar borra la copia
- **WHEN** el usuario guarda `plan.md` y pasa la siguiente copia
- **THEN** ya no hay copia de `plan.md`

#### Scenario: Salida normal
- **WHEN** el usuario sale con `Ctrl+Q` descartando los cambios
- **THEN** no queda ninguna copia

### Requirement: Recuperación al arrancar
Si al arrancar hay copias de una instancia que ya no está en marcha, la app SHALL preguntar si recuperarlas, sea cual sea la carpeta desde la que arranca ahora o desde la que arrancó la instancia que las dejó. Si el usuario acepta, cada documento SHALL abrirse con el texto recuperado como cambio sin guardar: en la pestaña del fichero si existe, o en una pestaña con su nombre si el fichero ya no existe o no tenía título. Si no acepta, las copias SHALL descartarse. Las copias de una instancia en marcha MUST NOT ofrecerse.

#### Scenario: Recuperar tras un cierre anómalo
- **WHEN** la app terminó sin salir con `Ctrl+Q` mientras `plan.md` tenía cambios sin guardar, y se vuelve a arrancar y se acepta la recuperación
- **THEN** la pestaña de `plan.md` muestra el texto recuperado, marcada como sin guardar, y el fichero en disco no ha cambiado

#### Scenario: Recuperar desde otra carpeta
- **WHEN** la app lanzada en `~/a` terminó de forma anómala con `~/a/plan.md` sin guardar, y se vuelve a lanzar en `~/b` y se acepta la recuperación
- **THEN** se abre una pestaña de `~/a/plan.md` con el texto recuperado, marcada como sin guardar

#### Scenario: Pestaña sin título
- **WHEN** la copia es de una pestaña sin título y se acepta la recuperación
- **THEN** se abre una pestaña sin título con ese texto, marcada como sin guardar

#### Scenario: Rechazar la recuperación
- **WHEN** el usuario responde que no
- **THEN** no se abre nada y las copias se borran

#### Scenario: Otra instancia en marcha
- **WHEN** las copias son de un proceso que sigue en marcha
- **THEN** la app no pregunta nada
