# Spec Delta

## ADDED Requirements

### Requirement: Vista previa dividida en directo
En una pestaña Markdown, `Alt+P` y el comando "toggle split preview" SHALL mostrar el editor y la vista previa renderizada lado a lado, o quitar la vista previa si ya estaba. La vista previa SHALL actualizarse sola, como mucho 0,3 s después de cada cambio del texto, aunque no esté guardado, y SHALL desplazarse a la misma altura proporcional que el cursor. El foco SHALL quedarse en el editor. En otras pestañas MUST NOT hacer nada.

#### Scenario: Escribir con la vista dividida
- **WHEN** el usuario pulsa `Alt+P` en un `.md` y escribe `# Hola`
- **THEN** se ven a la vez el texto y, a su derecha, el título `Hola` renderizado, y el foco sigue en el editor

#### Scenario: Quitar la vista dividida
- **WHEN** con la vista dividida el usuario pulsa `Alt+P`
- **THEN** solo se ve el editor, que ocupa todo el ancho

#### Scenario: Fichero que no es Markdown
- **WHEN** el usuario pulsa `Alt+P` en `notas.txt`
- **THEN** la pestaña no cambia

### Requirement: Acciones con la vista dividida
Con la vista dividida, guardar, buscar, reemplazar, ir a línea y la barra de estado SHALL funcionar como con el editor solo. `Ctrl+,` SHALL quitar la vista dividida y dejar el texto solo, y `Alt+P` desde la vista previa completa SHALL pasar a la dividida.

#### Scenario: Buscar con la vista dividida
- **WHEN** con la vista dividida el usuario pulsa `Ctrl+F`
- **THEN** se abre la barra de búsqueda sobre el editor

#### Scenario: De la vista previa completa a la dividida
- **WHEN** con la vista previa completa el usuario pulsa `Alt+P`
- **THEN** se ven el editor y la vista previa, y el foco está en el editor
