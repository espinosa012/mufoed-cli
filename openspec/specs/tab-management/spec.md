# tab-management Specification

## Purpose

Define cómo se abren, identifican, recorren, guardan y cierran los ficheros en pestañas, y cómo se protegen los cambios sin guardar al cerrar o salir.

## Requirements

### Requirement: Una pestaña por fichero
Al abrir un fichero, el sistema SHALL crear una pestaña con el nombre del fichero y darle el foco. Si el fichero ya está abierto, SHALL activar su pestaña existente en lugar de crear otra. Un fichero cuenta como abierto desde el momento en que se pide abrirlo y desde que se guarda con nombre una pestaña sin título, de modo que nunca haya dos pestañas para la misma ruta.

#### Scenario: Abrir un fichero nuevo
- **WHEN** el usuario selecciona `a.md` en el explorador y no está abierto
- **THEN** aparece una pestaña `a.md` activa con el foco en su editor

#### Scenario: Reabrir un fichero ya abierto
- **WHEN** `a.md` ya está abierto en una pestaña y el usuario lo vuelve a seleccionar
- **THEN** se activa la pestaña existente y el número de pestañas no cambia

#### Scenario: Aperturas rápidas
- **WHEN** se pide abrir `a.md` dos veces seguidas, antes de que la primera pestaña termine de montarse
- **THEN** solo existe una pestaña `a.md`

#### Scenario: Reabrir tras guardar con nombre
- **WHEN** el usuario guarda `untitled-1` como `ideas.md` y después selecciona `ideas.md` en el explorador
- **THEN** se activa la pestaña `ideas.md` existente y no se crea otra

### Requirement: Ficheros ilegibles
Si un fichero no se puede leer como texto UTF-8, el sistema SHALL mostrar una notificación de error y no SHALL abrir ninguna pestaña.

#### Scenario: Fichero binario
- **WHEN** el usuario selecciona un fichero que no es UTF-8 válido
- **THEN** se muestra una notificación de error y no se crea ninguna pestaña

### Requirement: Indicador de cambios sin guardar
La etiqueta de la pestaña SHALL terminar en `*` mientras el contenido difiera del último estado guardado, y SHALL perder el `*` cuando vuelva a coincidir o se guarde.

#### Scenario: Editar y deshacer
- **WHEN** el usuario escribe un carácter en `a.md` y después lo borra
- **THEN** la etiqueta pasa a `a.md*` y luego vuelve a `a.md`

#### Scenario: Guardar
- **WHEN** el usuario pulsa `Ctrl+S` en una pestaña `a.md*`
- **THEN** el fichero se escribe en disco, la etiqueta vuelve a `a.md` y se muestra la notificación "Saved a.md"

### Requirement: Ficheros sin título
`Ctrl+N` SHALL crear una pestaña vacía llamada `untitled-N`, donde N empieza en 1 y crece en cada creación durante la sesión.

#### Scenario: Dos ficheros nuevos
- **WHEN** el usuario pulsa `Ctrl+N` dos veces
- **THEN** existen las pestañas `untitled-1` y `untitled-2`

### Requirement: Guardar un fichero sin título
Al guardar una pestaña sin ruta, el sistema SHALL pedir un nombre de fichero, resolverlo relativo a la raíz del explorador y añadir la extensión `.md` si no tiene. La pestaña SHALL pasar a mostrar el nombre del fichero guardado.
- Si el destino ya existe, SHALL pedir confirmación antes de sobrescribirlo. "No" o `Esc` MUST NOT escribir nada y la pestaña sigue sin título.
- Si el destino ya está abierto en otra pestaña, MUST NOT guardar y SHALL avisar.

#### Scenario: Nombre sin extensión
- **WHEN** el usuario guarda `untitled-1` e introduce `ideas`
- **THEN** se crea `<raíz>/ideas.md` y la pestaña pasa a llamarse `ideas.md`

#### Scenario: Cancelar el guardado
- **WHEN** el usuario pulsa `Esc` en la petición de nombre
- **THEN** no se escribe ningún fichero y la pestaña sigue sin título

#### Scenario: Confirmar la sobrescritura
- **WHEN** `<raíz>/ideas.md` existe, no está abierto, el usuario guarda `untitled-1` como `ideas` y elige "Yes" al preguntar si sobrescribir
- **THEN** `ideas.md` pasa a tener el contenido de la pestaña y la pestaña se llama `ideas.md`

#### Scenario: Rechazar la sobrescritura
- **WHEN** `<raíz>/ideas.md` existe y el usuario elige "No" al preguntar si sobrescribir
- **THEN** `ideas.md` conserva su contenido y la pestaña sigue llamándose `untitled-1`, con sus cambios

#### Scenario: Destino abierto en otra pestaña
- **WHEN** `ideas.md` está abierto en otra pestaña y el usuario guarda `untitled-1` como `ideas`
- **THEN** se muestra un aviso, `ideas.md` no cambia y `untitled-1` sigue sin título

### Requirement: Ficheros de solo lectura
Al pulsar `Ctrl+S` en una pestaña de solo lectura, el sistema SHALL avisar de que el fichero es de solo lectura y no SHALL escribir nada.

#### Scenario: Guardar un PDF
- **WHEN** el usuario pulsa `Ctrl+S` en la pestaña de un PDF
- **THEN** se muestra el aviso "This file is read-only" y el fichero no se modifica

### Requirement: Navegación entre pestañas
`Ctrl+1` … `Ctrl+9` SHALL activar la pestaña en esa posición (si existe). `Ctrl+PgDown` y `Ctrl+PgUp` SHALL activar la pestaña siguiente y la anterior, volviendo al principio o al final al llegar a un extremo. La pestaña activada SHALL recibir el foco.

#### Scenario: Seleccionar por número
- **WHEN** hay tres pestañas y el usuario pulsa `Ctrl+3`
- **THEN** se activa la tercera pestaña

#### Scenario: Número sin pestaña
- **WHEN** hay dos pestañas y el usuario pulsa `Ctrl+5`
- **THEN** la pestaña activa no cambia

#### Scenario: Ciclo hacia delante
- **WHEN** la última pestaña está activa y el usuario pulsa `Ctrl+PgDown`
- **THEN** se activa la primera pestaña

### Requirement: Cerrar una pestaña
`Ctrl+W` SHALL cerrar la pestaña activa. Si tiene cambios sin guardar, el sistema SHALL preguntar antes:
- "Yes" guarda y cierra.
- "No" descarta y cierra.
- `Esc` cancela y mantiene la pestaña con sus cambios.

Al cerrarse la última pestaña, el foco SHALL pasar al explorador.

#### Scenario: Cerrar sin cambios
- **WHEN** el usuario pulsa `Ctrl+W` en una pestaña sin cambios
- **THEN** la pestaña se cierra sin preguntar

#### Scenario: Descartar cambios
- **WHEN** el usuario pulsa `Ctrl+W` en `a.md*` y elige "No"
- **THEN** la pestaña se cierra y el fichero en disco no cambia

#### Scenario: Guardar al cerrar
- **WHEN** el usuario pulsa `Ctrl+W` en `a.md*` y elige "Yes"
- **THEN** el fichero se guarda y la pestaña se cierra

#### Scenario: Cancelar el cierre
- **WHEN** el usuario pulsa `Ctrl+W` en `a.md*` y luego `Esc`
- **THEN** la pestaña sigue abierta como `a.md*` con sus cambios

#### Scenario: Cerrar la última pestaña
- **WHEN** el usuario cierra la única pestaña abierta
- **THEN** el foco pasa al explorador

### Requirement: Salir con cambios sin guardar
`Ctrl+Q` SHALL cerrar la aplicación de inmediato si no hay cambios sin guardar. Si los hay, SHALL preguntar por cada fichero modificado con las mismas opciones que al cerrar, y SHALL salir cuando no quede ninguno. Cada respuesta MUST aplicarse a la pestaña del fichero preguntado y a ninguna otra.

#### Scenario: Salir sin cambios
- **WHEN** ninguna pestaña tiene cambios y el usuario pulsa `Ctrl+Q`
- **THEN** la aplicación termina

#### Scenario: Salir descartando
- **WHEN** solo `a.md*` tiene cambios, el usuario pulsa `Ctrl+Q` y elige "No"
- **THEN** la aplicación termina sin modificar `a.md` en disco

#### Scenario: Cancelar la salida
- **WHEN** hay cambios, el usuario pulsa `Ctrl+Q` y luego `Esc`
- **THEN** la aplicación sigue abierta con los cambios intactos

#### Scenario: Varios ficheros modificados
- **WHEN** `a.md*`, `b.md*` y `c.md*` tienen cambios, `c.md` es la pestaña activa, el usuario pulsa `Ctrl+Q` y elige "Yes" en cada pregunta
- **THEN** se pregunta exactamente una vez por cada uno de los tres ficheros, los tres se guardan y la aplicación termina

### Requirement: Escritura atómica al guardar
Guardar cualquier fichero (texto o CSV) MUST reemplazarlo de forma atómica: si la escritura falla a mitad, el fichero en disco SHALL conservar íntegro su contenido anterior y SHALL mostrarse el error. Única excepción: si el directorio no permite crear ficheros pero el fichero sí es escribible, se escribe directamente. El fichero guardado SHALL conservar sus permisos. Si la ruta es un enlace simbólico, SHALL escribirse el fichero al que apunta y el enlace MUST seguir siendo un enlace.

#### Scenario: Fallo durante la escritura
- **WHEN** guardar `a.md` falla después de empezar a escribir (por ejemplo, disco lleno)
- **THEN** `a.md` conserva exactamente su contenido anterior, se muestra "Save failed" y la pestaña sigue marcada con `*`

#### Scenario: Permisos conservados
- **WHEN** el usuario guarda `script.sh`, que tiene permiso de ejecución
- **THEN** `script.sh` sigue siendo ejecutable

#### Scenario: Guardar a través de un enlace
- **WHEN** `nota.md` es un enlace simbólico a `real/nota.md` y el usuario lo edita y guarda
- **THEN** `real/nota.md` tiene el nuevo contenido y `nota.md` sigue siendo un enlace a él
