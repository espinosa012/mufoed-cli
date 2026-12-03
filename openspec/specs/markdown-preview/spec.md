# markdown-preview Specification

## Purpose

Define cómo se ve renderizado un fichero Markdown sin salir de su pestaña, en lugar del texto o a su lado y en directo.

## Requirements

### Requirement: Alternar la vista previa
En una pestaña Markdown, `Ctrl+,`, `Ctrl+T` y el comando "toggle view" SHALL alternar entre el texto y una vista previa renderizada de solo lectura con el texto actual (aunque no esté guardado). Al volver al texto, el cursor SHALL estar donde estaba y el foco en el editor. Cada pestaña SHALL recordar su modo al cambiar de pestaña. En un fichero que no es CSV ni Markdown, `Ctrl+,`, `Ctrl+T` y "toggle view" MUST NOT hacer nada.

#### Scenario: Ver un título renderizado
- **WHEN** el usuario escribe `# Hola` en un `.md` sin guardar y pulsa `Ctrl+,`
- **THEN** se ve un título `Hola` renderizado en lugar del texto, y la pestaña sigue marcada como sin guardar

#### Scenario: Volver al texto
- **WHEN** con la vista previa visible el usuario pulsa `Ctrl+,`
- **THEN** se ve el editor con el cursor donde estaba y el foco en él

#### Scenario: Fichero de texto plano
- **WHEN** el usuario pulsa `Ctrl+,` en `notas.txt`
- **THEN** se sigue viendo el editor sin cambios

#### Scenario: Con Ctrl+T
- **WHEN** el usuario pulsa `Ctrl+T` en un `.md` y después otra vez `Ctrl+T`
- **THEN** primero se ve la vista previa renderizada y después el editor con el foco en él

#### Scenario: Desde la paleta
- **WHEN** el usuario elige "toggle view" en la paleta en un `.md`
- **THEN** se ve la vista previa renderizada

### Requirement: Acciones durante la vista previa
Con la vista previa visible, guardar y cerrar SHALL funcionar como en el texto. `Ctrl+F`, `Ctrl+R` y `Ctrl+G` SHALL avisar de que hay que volver al texto y MUST NOT abrir la barra de búsqueda ni el diálogo. Los enlaces de la vista previa MUST NOT abrir el navegador.

#### Scenario: Guardar desde la vista previa
- **WHEN** el usuario edita un `.md`, pasa a la vista previa y pulsa `Ctrl+S`
- **THEN** el fichero se guarda con el texto editado

#### Scenario: Buscar en la vista previa
- **WHEN** con la vista previa visible el usuario pulsa `Ctrl+F`
- **THEN** aparece un aviso y no se abre la barra de búsqueda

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
