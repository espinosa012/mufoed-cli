# csv-editing Specification

## Purpose

Define la edición de ficheros CSV con dos vistas intercambiables (tabla y texto), su navegación y edición de celdas, el historial de deshacer y los anchos de columna. Por ahora solo cubre el comportamiento que es correcto hoy; la fidelidad de lectura y escritura se especificará en un change posterior.

## Requirements

### Requirement: Apertura en vista de tabla
Los ficheros `.csv` y `.tsv` SHALL abrirse en una vista de tabla. La primera fila del fichero es la cabecera, cada fila restante es una fila de datos numerada desde 1, y las celdas se separan con el delimitador del fichero (ver "Detección del delimitador"). El foco SHALL quedar en la tabla con el cursor en la primera celda.

#### Scenario: Abrir un CSV
- **WHEN** el usuario abre un fichero con `a,b` y `1,2`
- **THEN** se muestra una tabla con cabecera `a | b`, una fila `1 | 2` etiquetada `1` y el cursor en la celda `1`

#### Scenario: Abrir un TSV
- **WHEN** el usuario abre `datos.tsv` con `a<TAB>b` y `1<TAB>2`
- **THEN** se muestra una tabla con cabecera `a | b` y una fila `1 | 2`

### Requirement: Alternar vista de tabla y texto
`Ctrl+,`, `Ctrl+T` y el comando "toggle view" SHALL alternar entre la vista de tabla y la vista de texto del CSV. El foco SHALL pasar a la vista activa, y los cambios hechos en una vista SHALL verse en la otra.

#### Scenario: Editar en texto y volver a la tabla
- **WHEN** el usuario cambia a la vista de texto, cambia `1` por `9` y pulsa `Ctrl+,`
- **THEN** la tabla muestra `9` en esa celda

#### Scenario: Con Ctrl+T
- **WHEN** el foco está en la tabla de un CSV y el usuario pulsa `Ctrl+T`
- **THEN** se ve la vista de texto con el foco en ella

### Requirement: Colores por columna
Cada columna SHALL mostrarse con un color de la lista `csv.column_colors` del tema. Si hay más columnas que colores, la lista se reutiliza desde el principio.

#### Scenario: Más columnas que colores
- **WHEN** el tema define 7 colores y el CSV tiene 8 columnas
- **THEN** la octava columna usa el primer color

### Requirement: Edición de celdas en la tabla
En la vista de tabla:
- Escribir un carácter SHALL empezar a editar la celda, sustituyendo su valor.
- `F2` SHALL empezar a editar conservando el valor actual.
- `Enter` SHALL confirmar la edición y bajar a la celda inferior.
- `Tab` y `Shift+Tab` SHALL confirmar y moverse a la derecha y a la izquierda.
- `Esc` SHALL cancelar y restaurar el valor original.

#### Scenario: Sobrescribir una celda
- **WHEN** el cursor está en una celda con `1` y el usuario escribe `x` y pulsa `Enter`
- **THEN** la celda vale `x` y el cursor está en la celda inferior

#### Scenario: Cancelar una edición
- **WHEN** el usuario escribe `x` sobre una celda con `1` y pulsa `Esc`
- **THEN** la celda vuelve a valer `1`

### Requirement: Deshacer y rehacer en la tabla
`Ctrl+Z` SHALL deshacer, en orden inverso, las ediciones confirmadas de celdas y las inserciones de filas. `Ctrl+Y` SHALL rehacer lo deshecho. Durante una edición en curso, `Ctrl+Z` SHALL cancelarla.

#### Scenario: Deshacer una celda
- **WHEN** el usuario cambia una celda de `1` a `x` y pulsa `Ctrl+Z`
- **THEN** la celda vuelve a `1`, y con `Ctrl+Y` vuelve a `x`

### Requirement: Insertar filas
`Alt+Enter` en la tabla, o el comando "insert row" con una tabla CSV activa, SHALL insertar una fila vacía debajo de la actual y mover el cursor a ella, en la misma columna. Fuera de la vista de tabla de un CSV, "insert row" MUST NOT cambiar nada y SHALL avisar.

#### Scenario: Insertar debajo
- **WHEN** el cursor está en la fila 1 de un CSV con 2 filas de datos y el usuario pulsa `Alt+Enter`
- **THEN** hay 3 filas de datos, la fila 2 está vacía y el cursor está en ella

#### Scenario: Insertar desde la paleta
- **WHEN** el cursor está en la fila 1 de un CSV con 2 filas de datos y el usuario elige "insert row" en la paleta
- **THEN** hay 3 filas de datos, la fila 2 está vacía y el cursor está en ella

#### Scenario: Insertar fuera de una tabla
- **WHEN** el usuario elige "insert row" en un `.md`
- **THEN** aparece un aviso y el texto no cambia

### Requirement: Portapapeles de celdas
En la tabla, `Ctrl+C` SHALL copiar el valor de la celda actual al portapapeles del sistema, `Ctrl+X` SHALL copiarlo y vaciar la celda, y `Ctrl+V` SHALL sustituir el valor de la celda por el contenido del portapapeles, de forma que se pueda deshacer.

#### Scenario: Pegar en una celda
- **WHEN** el portapapeles contiene `hola` y el usuario pulsa `Ctrl+V` sobre una celda
- **THEN** la celda vale `hola`, y `Ctrl+Z` restaura el valor anterior

### Requirement: Anchos de columna
`Ctrl+Shift+→` y `Ctrl+Shift+←` SHALL ensanchar y estrechar la columna actual en 2 caracteres, entre 3 y 80. Arrastrar el borde de una columna con el ratón SHALL cambiar su ancho (mínimo 3). Cambiar un ancho SHALL conservar la celda del cursor y el desplazamiento de la tabla. Los anchos SHALL guardarse por fichero y restaurarse al reabrirlo.

#### Scenario: Ensanchar y reabrir
- **WHEN** el usuario ensancha la primera columna de `datos.csv` de 16 a 18, la cierra y la vuelve a abrir
- **THEN** la primera columna mide 18

#### Scenario: Ensanchar sin perder la posición
- **WHEN** el cursor está en la fila 41, columna 2, de un CSV de 100 filas y el usuario pulsa `Ctrl+Shift+→`
- **THEN** la columna 2 es 2 caracteres más ancha, el cursor sigue en la fila 41, columna 2, y la tabla no vuelve arriba

### Requirement: Vista de texto
La vista de texto SHALL mostrar el CSV como texto editable con números de línea, con el teclado descrito en "Teclado de la vista de texto".

#### Scenario: Borrar palabra en la vista de texto
- **WHEN** el cursor está al final de `uno,dos` en la vista de texto y el usuario pulsa `Alt+Backspace`
- **THEN** se borra la última palabra de la línea

### Requirement: Cambios sin guardar en CSV
La pestaña de un CSV SHALL mostrar `*` cuando su contenido difiera del último guardado, en cualquiera de las dos vistas, y SHALL perderlo al guardar. En la tabla, el contenido son los datos de las celdas. En la vista de texto es el texto, así que un cambio solo de formato (por ejemplo, añadir comillas innecesarias) también cuenta.

#### Scenario: Editar una celda
- **WHEN** el usuario cambia una celda de `datos.csv`
- **THEN** la pestaña pasa a `datos.csv*`

#### Scenario: Cambio de formato en la vista de texto
- **WHEN** en la vista de texto el usuario cambia `a,b` por `"a",b`
- **THEN** la pestaña pasa a `datos.csv*`, y al guardar el fichero contiene `"a",b`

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

### Requirement: Celda en edición visible
Mientras se edita una celda de la tabla, la celda SHALL mostrar el texto escrito seguido de un cursor `▏`, con un estilo propio. Al confirmar o cancelar SHALL volver a mostrarse como las demás.

#### Scenario: Editar con F2
- **WHEN** el usuario pulsa `F2` sobre una celda con `bb` y escribe `X`
- **THEN** la celda muestra `bbX▏` con el estilo de edición, y tras `Enter` muestra `bbX` sin cursor ni estilo de edición

### Requirement: Vaciar una celda
Sin una edición en curso, `Backspace` y `Supr` en la tabla SHALL vaciar la celda actual, y `Ctrl+Z` SHALL recuperar su valor.

#### Scenario: Backspace sin editar
- **WHEN** el cursor está en una celda con `aa`, sin edición en curso, y el usuario pulsa `Backspace`
- **THEN** la celda queda vacía, y `Ctrl+Z` la devuelve a `aa`

### Requirement: Edición de la cabecera
`Home` y `Ctrl+↑` en la tabla SHALL seleccionar la celda de cabecera de la columna actual: se resalta y el cursor de datos se oculta. Con la cabecera seleccionada:
- `←` / `→` SHALL cambiar de columna.
- Escribir o `F2` SHALL editarla como una celda.
- `Enter` SHALL confirmar y bajar a la fila 1.
- `Tab` / `Shift+Tab` SHALL confirmar y cambiar de columna.
- `Esc` SHALL cancelar la edición; sin edición, SHALL volver a la fila 1, igual que `↓`.

`Ctrl+Z` SHALL deshacer los cambios de cabecera.

#### Scenario: Renombrar una columna
- **WHEN** el cursor está en la fila 1, columna 1, de un CSV con cabecera `h1,h2` y fila `aa,bb`, y el usuario pulsa `Home`, escribe `id` y pulsa `Enter`
- **THEN** la cabecera es `id,h2`, la fila 1 sigue siendo `aa,bb` y el cursor está en la fila 1, columna 1

#### Scenario: Cambiar de columna en la cabecera
- **WHEN** con la cabecera de la columna 1 seleccionada el usuario pulsa `→` y `F2`, escribe `x` y pulsa `Enter`
- **THEN** la cabecera es `h1,h2x`

#### Scenario: Volver a los datos sin cambios
- **WHEN** con la cabecera seleccionada el usuario pulsa `Esc`
- **THEN** la cabecera no cambia, deja de estar resaltada y el cursor de datos vuelve a la fila 1 de esa columna

#### Scenario: Deshacer un cambio de cabecera
- **WHEN** el usuario renombra `h1` a `id` y pulsa `Ctrl+Z`
- **THEN** la cabecera vuelve a ser `h1,h2`

### Requirement: Teclado de la vista de texto
La vista de texto del CSV SHALL responder al teclado igual que el editor de texto (Escape, selección por páginas, palabras con `Ctrl` y `Alt`, `Ctrl+D`, portapapeles del sistema, `Ctrl+A/Z/Y`, `Ctrl+W`), sin asistentes de lenguaje ni auto-pares. `Tab` SHALL insertar un carácter de tabulación y MUST NOT mover el foco.

#### Scenario: Seleccionar por palabras
- **WHEN** el cursor está al principio de `uno,dos` en la vista de texto y el usuario pulsa `Alt+Shift+→`
- **THEN** queda seleccionada la palabra `uno`

#### Scenario: Tab en la vista de texto
- **WHEN** el usuario pulsa `Tab` al principio de una línea de la vista de texto
- **THEN** la línea empieza por un carácter de tabulación y el foco sigue en la vista de texto

#### Scenario: Duplicar línea
- **WHEN** el cursor está en la línea `aa,bb` sin selección y el usuario pulsa `Ctrl+D`
- **THEN** la línea `aa,bb` aparece dos veces seguidas

#### Scenario: Escape en la vista de texto
- **WHEN** hay texto seleccionado en la vista de texto y el usuario pulsa `Escape`
- **THEN** no queda nada seleccionado y el foco sigue en la vista de texto
