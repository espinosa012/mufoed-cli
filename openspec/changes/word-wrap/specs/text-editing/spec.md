# Spec Delta

## ADDED Requirements

### Requirement: Ajuste de línea
`Alt+Z` (o el comando "toggle word wrap") SHALL activar o desactivar el ajuste de línea visual en la pestaña de texto activa, también en la vista de texto del CSV, sin cambiar el texto, y avisar con `Word wrap on` / `Word wrap off`. Por defecto el ajuste SHALL estar activado en Markdown y texto plano, y desactivado en el resto de lenguajes y en la vista de texto del CSV.

#### Scenario: Markdown se ajusta por defecto
- **WHEN** el usuario abre un `.md` con una línea más ancha que el editor
- **THEN** la línea se ve partida en varias filas y no hace falta desplazarse en horizontal

#### Scenario: Desactivar en Markdown
- **WHEN** en ese `.md` el usuario pulsa `Alt+Z`
- **THEN** la línea se ve en una sola fila, aparece `Word wrap off` y el texto no cambia

#### Scenario: Código sin ajuste
- **WHEN** el usuario abre un `.py`
- **THEN** el ajuste está desactivado, y `Alt+Z` lo activa
