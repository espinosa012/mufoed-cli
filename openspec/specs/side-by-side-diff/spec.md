# side-by-side-diff Specification

## Purpose

Mostrar las diferencias entre dos versiones de un fichero en pantalla partida, como el visor de diferencias de JetBrains: la versión antigua a la izquierda, la nueva a la derecha, alineadas y coloreadas, con navegación entre cambios.

## Requirements

### Requirement: Dos columnas alineadas
El visor SHALL mostrar a pantalla completa el fichero entero en dos columnas: a la izquierda la versión antigua y a la derecha la nueva, cada línea con su número. Las líneas iguales SHALL quedar enfrentadas; donde un lado no tiene línea (borrada o añadida) SHALL dejarse un hueco para mantener la alineación. Ambas columnas SHALL desplazarse juntas. Una cabecera SHALL nombrar el fichero y cada versión.

#### Scenario: Línea añadida
- **WHEN** la versión nueva añade `tres` tras `dos` en un fichero `uno`, `dos`
- **THEN** la fila de `tres` tiene un hueco a la izquierda y `3 tres` a la derecha, y `uno` y `dos` están enfrentadas

#### Scenario: Ficheros largos
- **WHEN** el fichero tiene más líneas que la pantalla y el usuario baja con `PgDn`
- **THEN** las dos columnas se desplazan a la vez y siguen alineadas

### Requirement: Colores de los cambios
Las líneas borradas SHALL tener un fondo propio en la columna izquierda, las añadidas otro en la derecha y las modificadas un tercero en ambas; dentro de una línea modificada, los caracteres que cambian SHALL resaltarse con un tono más intenso. Los colores SHALL salir de la paleta del tema.

#### Scenario: Línea modificada
- **WHEN** la línea `dos` pasa a ser `DOS`
- **THEN** la fila muestra `dos` a la izquierda y `DOS` a la derecha con el color de modificada, y las letras cambiadas resaltadas

### Requirement: Navegación entre cambios
`n` o `F7` SHALL llevar al siguiente bloque de cambios y `p` o `Shift+F7` al anterior, dejándolo visible; al abrir, el visor SHALL situarse en el primer cambio. La cabecera SHALL indicar `change i/N` (o `No differences` si los textos son iguales). Flechas, `PgUp`/`PgDn` y `Home`/`End` SHALL desplazar la vista; izquierda y derecha, el texto de ambas columnas en horizontal. `Esc` SHALL cerrar el visor.

#### Scenario: Saltar al siguiente cambio
- **WHEN** el fichero tiene cambios en las líneas 3 y 200, el visor muestra el primero y el usuario pulsa `n`
- **THEN** la vista muestra la línea 200 y la cabecera indica `change 2/2`

### Requirement: Ficheros no comparables
Si alguna de las dos versiones es binaria o no es texto UTF-8, el visor MUST NOT intentar compararlas y SHALL mostrar `Binary file`. Un fichero añadido SHALL mostrarse con la columna izquierda vacía y uno borrado con la derecha vacía.

#### Scenario: Fichero añadido
- **WHEN** se abre el diff de un fichero que el commit añadió
- **THEN** todas sus líneas aparecen como añadidas a la derecha y la izquierda queda vacía
