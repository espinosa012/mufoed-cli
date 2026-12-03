# Spec Delta

## MODIFIED Requirements

### Requirement: Alternar vista de tabla y texto
`Ctrl+,`, `Ctrl+T` y el comando "toggle view" SHALL alternar entre la vista de tabla y la vista de texto del CSV. El foco SHALL pasar a la vista activa, y los cambios hechos en una vista SHALL verse en la otra.

#### Scenario: Editar en texto y volver a la tabla
- **WHEN** el usuario cambia a la vista de texto, cambia `1` por `9` y pulsa `Ctrl+,`
- **THEN** la tabla muestra `9` en esa celda

#### Scenario: Con Ctrl+T
- **WHEN** el foco está en la tabla de un CSV y el usuario pulsa `Ctrl+T`
- **THEN** se ve la vista de texto con el foco en ella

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
