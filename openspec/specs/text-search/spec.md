# text-search Specification

## Purpose

Define cómo se busca y reemplaza texto en el editor y en la vista de texto del CSV, y cómo se salta a una línea o fila.

## Requirements

### Requirement: Buscar
`Ctrl+F` (o el comando "find") SHALL abrir una barra de búsqueda, prerrellenada con la selección si es de una línea. Al escribir SHALL seleccionar la primera coincidencia desde el cursor. `Enter` / `F3` SHALL ir a la siguiente y `Shift+Enter` / `Shift+F3` a la anterior, volviendo al otro extremo al terminar. La barra SHALL mostrar `<actual>/<total>`, o `No results`. Por defecto MUST NOT distinguir mayúsculas; `Alt+C` lo alterna.

#### Scenario: Buscar y avanzar
- **WHEN** el texto es `uno dos uno tres uno`, el cursor está al principio y el usuario pulsa `Ctrl+F`, escribe `uno` y pulsa `Enter`
- **THEN** queda seleccionado el segundo `uno` y la barra muestra `2/3`

#### Scenario: Volver al principio
- **WHEN** está seleccionada la última coincidencia y el usuario pulsa `Enter`
- **THEN** queda seleccionada la primera y la barra muestra `1/3`

#### Scenario: Sin resultados
- **WHEN** el usuario busca `cuatro` en ese texto
- **THEN** la selección no cambia y la barra muestra `No results`

#### Scenario: Mayúsculas
- **WHEN** el texto es `Uno uno`, el usuario busca `uno` y pulsa `Alt+C`
- **THEN** antes de `Alt+C` hay 2 coincidencias y después 1

### Requirement: Cerrar la búsqueda
`Esc` en la barra SHALL cerrarla y devolver el foco al editor, con la coincidencia actual seleccionada. La barra SHALL cerrarse también al cambiar de pestaña o de vista del CSV.

#### Scenario: Esc
- **WHEN** la barra muestra `2/3` y el usuario pulsa `Esc`
- **THEN** la barra desaparece, el foco está en el editor y el segundo `uno` sigue seleccionado

### Requirement: Reemplazar
`Ctrl+R` (o el comando "replace") SHALL abrir la barra con un campo de reemplazo; `Tab` SHALL pasar de un campo a otro. En el campo de reemplazo, `Enter` SHALL reemplazar la coincidencia actual y seleccionar la siguiente, y `Alt+A` SHALL reemplazar todas en una sola edición, que un `Ctrl+Z` deshace. En un fichero de solo lectura MUST NOT reemplazar y SHALL avisar.

#### Scenario: Reemplazar una
- **WHEN** en `uno dos uno` el usuario busca `uno`, escribe `1` como reemplazo y pulsa `Enter` en ese campo
- **THEN** el texto es `1 dos uno` y queda seleccionado el segundo `uno`

#### Scenario: Reemplazar todas y deshacer
- **WHEN** en `uno dos uno` el usuario reemplaza todas las apariciones de `uno` por `1` y luego pulsa `Ctrl+Z` en el editor
- **THEN** tras `Alt+A` el texto es `1 dos 1`, y tras `Ctrl+Z` vuelve a ser `uno dos uno`

#### Scenario: Solo lectura
- **WHEN** el usuario pulsa `Ctrl+R` en un PDF abierto
- **THEN** aparece un aviso de que el fichero es de solo lectura y el texto no cambia

### Requirement: Dónde se busca
Buscar y reemplazar SHALL funcionar en el editor de texto y en la vista de texto del CSV. En la tabla CSV, `Ctrl+F` y `Ctrl+R` SHALL avisar de que hay que pasar a la vista de texto y MUST NOT abrir la barra.

#### Scenario: Vista de texto del CSV
- **WHEN** el usuario pasa un CSV a la vista de texto y busca un valor que aparece en él
- **THEN** la coincidencia queda seleccionada en la vista de texto

#### Scenario: Tabla CSV
- **WHEN** el usuario pulsa `Ctrl+F` en la tabla de un CSV
- **THEN** aparece un aviso y no se abre la barra

### Requirement: Ir a línea
`Ctrl+G` (o el comando "go to line") SHALL abrir un diálogo que acepta `<línea>` o `<línea>:<columna>`, contados desde 1, y mover el cursor allí. En la tabla CSV SHALL ir a esa fila de datos, en la misma columna. Un valor mal escrito o fuera de rango SHALL mostrar un error sin cerrar el diálogo; `Esc` SHALL cancelarlo.

#### Scenario: Línea y columna
- **WHEN** en un fichero de 200 líneas el usuario pulsa `Ctrl+G`, escribe `120:3` y pulsa `Enter`
- **THEN** el cursor está en la línea 120, columna 3

#### Scenario: Fuera de rango
- **WHEN** el usuario escribe `500` en ese fichero
- **THEN** el diálogo sigue abierto con un error y el cursor no se mueve

#### Scenario: Fila de la tabla
- **WHEN** en la tabla de un CSV de 50 filas, con el cursor en la columna 2, el usuario va a la línea `30`
- **THEN** el cursor está en la fila 30, columna 2
