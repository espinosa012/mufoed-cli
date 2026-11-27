# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
