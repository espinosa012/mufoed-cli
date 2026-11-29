# Spec Delta

## ADDED Requirements

### Requirement: Estado de la vista previa
Con la vista previa de un Markdown visible, la barra de estado SHALL mostrar `Preview | Markdown`.

#### Scenario: Pasar a la vista previa
- **WHEN** el usuario pulsa `Ctrl+,` en `notas.md`
- **THEN** la barra de estado muestra `Preview | Markdown`, y al volver al texto muestra otra vez la línea y la columna
