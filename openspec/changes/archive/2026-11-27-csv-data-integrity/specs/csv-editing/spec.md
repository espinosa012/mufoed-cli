# Spec Delta

## MODIFIED Requirements

### Requirement: Apertura en vista de tabla
Los ficheros `.csv` y `.tsv` SHALL abrirse en una vista de tabla. La primera fila del fichero es la cabecera, cada fila restante es una fila de datos numerada desde 1, y las celdas se separan con el delimitador del fichero (ver "Detección del delimitador"). El foco SHALL quedar en la tabla con el cursor en la primera celda.

#### Scenario: Abrir un CSV
- **WHEN** el usuario abre un fichero con `a,b` y `1,2`
- **THEN** se muestra una tabla con cabecera `a | b`, una fila `1 | 2` etiquetada `1` y el cursor en la celda `1`

#### Scenario: Abrir un TSV
- **WHEN** el usuario abre `datos.tsv` con `a<TAB>b` y `1<TAB>2`
- **THEN** se muestra una tabla con cabecera `a | b` y una fila `1 | 2`

### Requirement: Cambios sin guardar en CSV
La pestaña de un CSV SHALL mostrar `*` cuando su contenido difiera del último guardado, en cualquiera de las dos vistas, y SHALL perderlo al guardar. En la tabla, el contenido son los datos de las celdas. En la vista de texto es el texto, así que un cambio solo de formato (por ejemplo, añadir comillas innecesarias) también cuenta.

#### Scenario: Editar una celda
- **WHEN** el usuario cambia una celda de `datos.csv`
- **THEN** la pestaña pasa a `datos.csv*`

#### Scenario: Cambio de formato en la vista de texto
- **WHEN** en la vista de texto el usuario cambia `a,b` por `"a",b`
- **THEN** la pestaña pasa a `datos.csv*`, y al guardar el fichero contiene `"a",b`

## ADDED Requirements

### Requirement: Detección del delimitador
Al abrir un CSV, el sistema SHALL detectar el delimitador a partir del contenido, entre `,`, `;`, `|` y tabulador. Si la detección no es concluyente (fichero vacío, una sola columna o resultados ambiguos), SHALL usar el delimitador por defecto de la configuración. Los ficheros `.tsv` MUST usar siempre tabulador.

#### Scenario: Punto y coma con valor por defecto coma
- **WHEN** el delimitador por defecto es `,` y el usuario abre un fichero con `a;b` y `1;2`
- **THEN** la tabla muestra dos columnas `a` y `b`

#### Scenario: Una sola columna
- **WHEN** el delimitador por defecto es `;` y el usuario abre un fichero con `nombre` y `Ana`
- **THEN** el fichero usa `;` como delimitador y la tabla muestra una columna `nombre`

#### Scenario: TSV con comas en los valores
- **WHEN** el usuario abre `datos.tsv` con `a,b<TAB>c` y `1,2<TAB>3`
- **THEN** la tabla muestra dos columnas `a,b` y `c`

### Requirement: Delimitador propio de cada fichero
Cada CSV abierto SHALL conservar el delimitador con el que se abrió, tanto para interpretar la vista de texto como para guardar. Cambiar el delimitador por defecto en la configuración MUST NOT alterar los CSV ya abiertos.

#### Scenario: Cambiar el ajuste con un fichero abierto
- **WHEN** `datos.csv` está abierto con delimitador `;`, el usuario cambia el delimitador por defecto a `,` y guarda `datos.csv` tras editar una celda
- **THEN** el fichero se escribe con `;` como delimitador y la tabla no cambia al cambiar el ajuste

### Requirement: Lectura y escritura fieles al formato CSV
El sistema SHALL leer y escribir los CSV respetando el entrecomillado estándar:
- Un valor entre comillas puede contener el delimitador, comillas duplicadas (`""`) y saltos de línea.
- Al guardar, todo valor que contenga el delimitador, comillas o saltos de línea MUST escribirse entrecomillado, de modo que al volver a leer el fichero se obtengan exactamente las mismas celdas.

#### Scenario: Delimitador dentro de un valor
- **WHEN** el usuario abre un fichero con `id,nombre` y `1,"Pérez, Ana"`, edita la celda `id` a `2` y guarda
- **THEN** el fichero contiene `2,"Pérez, Ana"` y al reabrirlo la segunda columna vale `Pérez, Ana`

#### Scenario: Campo multilínea
- **WHEN** el usuario abre un fichero cuya segunda fila es `1,"línea 1` seguida de `línea 2"`
- **THEN** la tabla muestra una sola fila de datos cuya segunda celda contiene `línea 1` y `línea 2` separadas por un salto de línea

#### Scenario: Comillas dentro de un valor
- **WHEN** el usuario escribe `dijo "hola"` en una celda y guarda
- **THEN** el fichero contiene `"dijo ""hola"""` en esa posición y al reabrirlo la celda vale `dijo "hola"`

### Requirement: Guardar sin cambios conserva el fichero
Si al guardar los datos del CSV coinciden con los últimos guardados, el sistema MUST escribir el contenido original byte a byte, sin normalizar comillas, espacios, fin de línea ni salto final. Esto incluye el caso en que se editó y después se deshizo la edición.

#### Scenario: Guardar sin editar
- **WHEN** el usuario abre un fichero con comillas innecesarias (`"a","b"`) y fin de línea `\r\n`, y pulsa `Ctrl+S` sin editar
- **THEN** el fichero en disco es idéntico byte a byte al original

#### Scenario: Editar y deshacer
- **WHEN** el usuario cambia una celda, pulsa `Ctrl+Z` y guarda
- **THEN** el fichero en disco es idéntico byte a byte al original

### Requirement: Fin de línea y salto final
Al guardar un CSV modificado, el sistema SHALL usar el mismo fin de línea que tenía el fichero (`\n`, `\r\n` o `\r`) y SHALL terminar el fichero en salto de línea solo si el original terminaba así. Un CSV nuevo o vacío SHALL usar `\n` y terminar en salto de línea.

#### Scenario: Fichero CRLF editado
- **WHEN** el usuario edita una celda de un fichero con fin de línea `\r\n` y guarda
- **THEN** todas las líneas del fichero terminan en `\r\n`

#### Scenario: Sin salto final
- **WHEN** el fichero original no termina en salto de línea y el usuario edita una celda y guarda
- **THEN** el fichero guardado tampoco termina en salto de línea

### Requirement: CSV con solo cabecera
Un CSV con una única fila SHALL mostrar esa fila como cabecera y ninguna fila de datos. `Alt+Enter` en esa tabla SHALL añadir la primera fila de datos vacía.

#### Scenario: Abrir solo cabecera
- **WHEN** el usuario abre un fichero que solo contiene `a,b,c`
- **THEN** la tabla muestra la cabecera `a | b | c`, cero filas de datos y la pestaña no tiene `*`

#### Scenario: Añadir la primera fila
- **WHEN** el usuario pulsa `Alt+Enter` en esa tabla, escribe `1` en la primera celda y guarda
- **THEN** el fichero contiene la cabecera `a,b,c` y una fila `1,,`

### Requirement: CSV vacío
Un CSV vacío SHALL abrirse sin errores, con la tabla sin columnas y la vista de texto vacía y editable. Lo escrito en la vista de texto SHALL aparecer en la tabla al alternar.

#### Scenario: Rellenar un CSV vacío
- **WHEN** el usuario abre un CSV vacío, pasa a la vista de texto, escribe `x,y` y `1,2` y vuelve a la tabla
- **THEN** la tabla muestra la cabecera `x | y` y una fila `1 | 2`

### Requirement: Filas irregulares
Las filas con un número de celdas distinto al de la cabecera SHALL mostrarse completas:
- La tabla tiene tantas columnas como la fila más larga.
- Las celdas que faltan se muestran vacías y las cabeceras que faltan, sin nombre.

Al guardar, cada fila MUST conservar su número de celdas original, salvo que el usuario edite una celda fuera de su longitud; en ese caso la fila se amplía hasta esa celda.

#### Scenario: Fila más larga que la cabecera
- **WHEN** el usuario abre un fichero con `a,b` y `1,2,3`
- **THEN** la tabla tiene tres columnas, la tercera cabecera está vacía y la fila muestra `1 | 2 | 3`

#### Scenario: Fila corta guardada sin tocarla
- **WHEN** el fichero tiene `a,b,c`, `1` y `4,5,6`, el usuario edita solo la celda `6` a `7` y guarda
- **THEN** el fichero contiene `a,b,c`, `1` y `4,5,7`

#### Scenario: Editar una celda que faltaba
- **WHEN** en ese mismo fichero el usuario escribe `x` en la tercera celda de la fila `1` y guarda
- **THEN** esa fila se guarda como `1,,x`

### Requirement: Abrir no marca cambios
Abrir un CSV o alternar de vista sin editar MUST NOT marcar la pestaña como modificada, sea cual sea su contenido: vacío, solo cabecera, filas irregulares, comillas o CRLF.

#### Scenario: Abrir y alternar
- **WHEN** el usuario abre `datos.csv` con filas irregulares y pulsa `Ctrl+,` dos veces
- **THEN** la pestaña sigue llamándose `datos.csv`, sin `*`

### Requirement: Fidelidad de la vista de texto
Mientras no se edite en la tabla, alternar entre la vista de texto y la tabla SHALL conservar exactamente el texto escrito en la vista de texto, aunque no sea CSV bien formado (por ejemplo, con una comilla sin cerrar). Guardar desde la vista de texto SHALL escribir ese texto tal cual.

#### Scenario: Comilla sin cerrar
- **WHEN** el usuario escribe `a,"b` en la vista de texto, pasa a la tabla y vuelve a la vista de texto sin editar
- **THEN** la vista de texto contiene exactamente `a,"b`
