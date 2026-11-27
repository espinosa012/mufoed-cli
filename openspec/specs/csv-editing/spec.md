# csv-editing Specification

## Purpose

Define la edición de ficheros CSV con dos vistas intercambiables (tabla y texto), su navegación y edición de celdas, el historial de deshacer y los anchos de columna. Por ahora solo cubre el comportamiento que es correcto hoy; la fidelidad de lectura y escritura se especificará en un change posterior.

## Requirements

### Requirement: Apertura en vista de tabla
Los ficheros `.csv` SHALL abrirse en una vista de tabla. La primera fila del fichero es la cabecera, cada fila restante es una fila de datos numerada desde 1, y las celdas se separan con el delimitador configurado. El foco SHALL quedar en la tabla con el cursor en la primera celda.

#### Scenario: Abrir un CSV
- **WHEN** el usuario abre un fichero con `a,b` y `1,2`, con el delimitador `,`
- **THEN** se muestra una tabla con cabecera `a | b`, una fila `1 | 2` etiquetada `1` y el cursor en la celda `1`

### Requirement: Alternar vista de tabla y texto
`Ctrl+,` SHALL alternar entre la vista de tabla y la vista de texto del CSV. El foco SHALL pasar a la vista activa, y los cambios hechos en una vista SHALL verse en la otra.

#### Scenario: Editar en texto y volver a la tabla
- **WHEN** el usuario cambia a la vista de texto, cambia `1` por `9` y pulsa `Ctrl+,`
- **THEN** la tabla muestra `9` en esa celda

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
`Alt+Enter` en la tabla SHALL insertar una fila vacía debajo de la actual y mover el cursor a ella, en la misma columna.

#### Scenario: Insertar debajo
- **WHEN** el cursor está en la fila 1 de un CSV con 2 filas de datos y el usuario pulsa `Alt+Enter`
- **THEN** hay 3 filas de datos, la fila 2 está vacía y el cursor está en ella

### Requirement: Portapapeles de celdas
En la tabla, `Ctrl+C` SHALL copiar el valor de la celda actual al portapapeles del sistema, `Ctrl+X` SHALL copiarlo y vaciar la celda, y `Ctrl+V` SHALL sustituir el valor de la celda por el contenido del portapapeles, de forma que se pueda deshacer.

#### Scenario: Pegar en una celda
- **WHEN** el portapapeles contiene `hola` y el usuario pulsa `Ctrl+V` sobre una celda
- **THEN** la celda vale `hola`, y `Ctrl+Z` restaura el valor anterior

### Requirement: Anchos de columna
`Ctrl+Shift+→` y `Ctrl+Shift+←` SHALL ensanchar y estrechar la columna actual en 2 caracteres, entre 3 y 80. Arrastrar el borde de una columna con el ratón SHALL cambiar su ancho (mínimo 3). Los anchos SHALL guardarse por fichero y restaurarse al reabrirlo.

#### Scenario: Ensanchar y reabrir
- **WHEN** el usuario ensancha la primera columna de `datos.csv` de 16 a 18, la cierra y la vuelve a abrir
- **THEN** la primera columna mide 18

### Requirement: Vista de texto
La vista de texto SHALL mostrar el CSV como texto editable con números de línea. Admite:
- `Ctrl+A` para seleccionar todo.
- `Alt+←/→` para moverse por palabras.
- `Alt+Backspace/Delete` para borrar palabras.
- `Ctrl+W` para cerrar la pestaña.

#### Scenario: Borrar palabra en la vista de texto
- **WHEN** el cursor está al final de `uno,dos` en la vista de texto y el usuario pulsa `Alt+Backspace`
- **THEN** se borra la última palabra de la línea

### Requirement: Cambios sin guardar en CSV
La pestaña de un CSV SHALL mostrar `*` cuando los datos difieran de los últimos guardados, en cualquiera de las dos vistas, y SHALL perderlo al guardar.

#### Scenario: Editar una celda
- **WHEN** el usuario cambia una celda de `datos.csv`
- **THEN** la pestaña pasa a `datos.csv*`
