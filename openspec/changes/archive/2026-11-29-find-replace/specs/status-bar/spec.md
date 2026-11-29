# Spec Delta

## ADDED Requirements

### Requirement: Barra de estado visible
La barra de estado SHALL ocupar su propia fila, justo encima del pie de atajos, sin que nada la tape. Con la barra de búsqueda abierta, esta SHALL quedar encima de la barra de estado.

#### Scenario: Sin barra de búsqueda
- **WHEN** hay un fichero abierto
- **THEN** la penúltima fila de la pantalla muestra la barra de estado y la última el pie de atajos

#### Scenario: Con barra de búsqueda
- **WHEN** el usuario pulsa `Ctrl+F`
- **THEN** la barra de búsqueda aparece encima de la barra de estado, y las dos y el pie de atajos son visibles a la vez
