# Spec Delta

## ADDED Requirements

### Requirement: Atajos configurables
La clave `keybindings` de `config.json` SHALL asociar el ID de un atajo (el nombre de su acción: `save_file`, `find`, `quick_open`, `duplicate_selection_or_line`…) a una tecla o a varias separadas por comas, que SHALL sustituir a las de serie al arrancar y mostrarse en el pie de atajos.

#### Scenario: Cambiar la tecla de buscar
- **WHEN** `config.json` tiene `"keybindings": {"find": "ctrl+k"}` y el usuario pulsa `Ctrl+K` en un fichero abierto
- **THEN** se abre la barra de búsqueda, y `Ctrl+F` ya no la abre

### Requirement: Atajos no válidos o en conflicto
Un ID desconocido o una tecla con formato no válido en `keybindings` SHALL ignorarse, con un aviso al arrancar. Si una tecla nueva choca con otro atajo de la app, SHALL ganar la nueva y SHALL avisarse una vez. Si la tecla ya la usa el editor, el CSV o el explorador, ahí SHALL conservar su función y SHALL avisarse al arrancar.

#### Scenario: ID desconocido
- **WHEN** `config.json` tiene `"keybindings": {"volar": "ctrl+k"}`
- **THEN** al arrancar aparece `Ignored shortcuts in config.json: volar` y los atajos no cambian

#### Scenario: Tecla del editor
- **WHEN** `config.json` tiene `"keybindings": {"save_file": "f6"}`
- **THEN** al arrancar aparece un aviso de que `f6` lo usa el editor (`select_line`) y de que `save_file` funciona fuera de él
