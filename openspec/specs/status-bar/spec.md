# status-bar Specification

## Purpose

Define qué muestra la barra de estado para cada tipo de pestaña (texto, tabla CSV, vista de texto CSV) y cuándo se actualiza.

## Requirements

### Requirement: Estado de un fichero de texto
Con un editor de texto activo, la barra de estado SHALL mostrar `Ln <línea>, Col <columna> | <lenguaje>`, con línea y columna del cursor contadas desde 1 y el nombre visible del lenguaje (`Plain text` si no se reconoce). Con selección SHALL añadir `| <n> selected`, donde `n` es el número de caracteres seleccionados.

#### Scenario: Cursor en un Markdown
- **WHEN** el cursor está en la línea 12, columna 5, de `notas.md`
- **THEN** la barra de estado muestra `Ln 12, Col 5 | Markdown`

#### Scenario: Con selección
- **WHEN** hay 4 caracteres seleccionados en `a.txt` y el cursor está en la línea 1, columna 5
- **THEN** la barra de estado muestra `Ln 1, Col 5 | Plain text | 4 selected`

### Requirement: Estado de la tabla CSV
Con un CSV en vista de tabla, la barra de estado SHALL mostrar `Rows: <filas> | Row: <fila>` (fila del cursor contada desde 1) seguido de una vista previa de la fila, como hasta ahora. Con la cabecera seleccionada SHALL mostrar `Rows: <filas> | Header` seguido de una vista previa de la cabecera.

#### Scenario: Mover el cursor por la tabla
- **WHEN** el cursor de la tabla de un CSV de 50 filas baja de la fila 1 a la 4
- **THEN** la barra de estado muestra `Rows: 50 | Row: 4` y la vista previa de la fila 4

#### Scenario: Cabecera seleccionada
- **WHEN** el usuario pulsa `Home` en la tabla de un CSV de 2 filas con cabecera `h1,h2`
- **THEN** la barra de estado muestra `Rows: 2 | Header | h1 | h2`

### Requirement: Estado de la vista de texto CSV
Con un CSV en vista de texto, la barra de estado SHALL mostrar lo mismo que para un fichero de texto, con `CSV` como lenguaje.

#### Scenario: Alternar a la vista de texto
- **WHEN** el usuario pasa un CSV a la vista de texto con el cursor al principio
- **THEN** la barra de estado muestra `Ln 1, Col 1 | CSV`

### Requirement: Actualización de la barra de estado
La barra de estado SHALL reflejar siempre la pestaña activa: se actualiza al mover el cursor o cambiar la selección, al cambiar de pestaña o de vista, al editar y al cambiar el lenguaje tras guardar con otro nombre. Sin pestañas abiertas SHALL quedar vacía.

#### Scenario: Cambio de pestaña
- **WHEN** el usuario pasa de un CSV en vista de tabla a `notas.md`
- **THEN** la barra de estado muestra la línea, la columna y `Markdown`

#### Scenario: Cerrar la última pestaña
- **WHEN** el usuario cierra la única pestaña abierta
- **THEN** la barra de estado queda vacía

### Requirement: Barra de estado visible
La barra de estado SHALL ocupar su propia fila, justo encima del pie de atajos, sin que nada la tape. Con la barra de búsqueda abierta, esta SHALL quedar encima de la barra de estado.

#### Scenario: Sin barra de búsqueda
- **WHEN** hay un fichero abierto
- **THEN** la penúltima fila de la pantalla muestra la barra de estado y la última el pie de atajos

#### Scenario: Con barra de búsqueda
- **WHEN** el usuario pulsa `Ctrl+F`
- **THEN** la barra de búsqueda aparece encima de la barra de estado, y las dos y el pie de atajos son visibles a la vez

### Requirement: Estado de la vista previa
Con la vista previa de un Markdown visible, la barra de estado SHALL mostrar `Preview | Markdown`.

#### Scenario: Pasar a la vista previa
- **WHEN** el usuario pulsa `Ctrl+,` en `notas.md`
- **THEN** la barra de estado muestra `Preview | Markdown`, y al volver al texto muestra otra vez la línea y la columna
