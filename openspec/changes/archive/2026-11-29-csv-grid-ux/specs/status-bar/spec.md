# Spec Delta

## MODIFIED Requirements

### Requirement: Estado de la tabla CSV
Con un CSV en vista de tabla, la barra de estado SHALL mostrar `Rows: <filas> | Row: <fila>` (fila del cursor contada desde 1) seguido de una vista previa de la fila, como hasta ahora. Con la cabecera seleccionada SHALL mostrar `Rows: <filas> | Header` seguido de una vista previa de la cabecera.

#### Scenario: Mover el cursor por la tabla
- **WHEN** el cursor de la tabla de un CSV de 50 filas baja de la fila 1 a la 4
- **THEN** la barra de estado muestra `Rows: 50 | Row: 4` y la vista previa de la fila 4

#### Scenario: Cabecera seleccionada
- **WHEN** el usuario pulsa `Home` en la tabla de un CSV de 2 filas con cabecera `h1,h2`
- **THEN** la barra de estado muestra `Rows: 2 | Header | h1 | h2`
