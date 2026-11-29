# markdown-preview Specification

## Purpose

Define cómo se ve renderizado un fichero Markdown sin salir de su pestaña.

## Requirements

### Requirement: Alternar la vista previa
En una pestaña Markdown, `Ctrl+,` SHALL alternar entre el texto y una vista previa renderizada de solo lectura con el texto actual (aunque no esté guardado). Al volver al texto, el cursor SHALL estar donde estaba y el foco en el editor. Cada pestaña SHALL recordar su modo al cambiar de pestaña. En un fichero que no es CSV ni Markdown, `Ctrl+,` MUST NOT hacer nada.

#### Scenario: Ver un título renderizado
- **WHEN** el usuario escribe `# Hola` en un `.md` sin guardar y pulsa `Ctrl+,`
- **THEN** se ve un título `Hola` renderizado en lugar del texto, y la pestaña sigue marcada como sin guardar

#### Scenario: Volver al texto
- **WHEN** con la vista previa visible el usuario pulsa `Ctrl+,`
- **THEN** se ve el editor con el cursor donde estaba y el foco en él

#### Scenario: Fichero de texto plano
- **WHEN** el usuario pulsa `Ctrl+,` en `notas.txt`
- **THEN** se sigue viendo el editor sin cambios

### Requirement: Acciones durante la vista previa
Con la vista previa visible, guardar y cerrar SHALL funcionar como en el texto. `Ctrl+F`, `Ctrl+R` y `Ctrl+G` SHALL avisar de que hay que volver al texto y MUST NOT abrir la barra de búsqueda ni el diálogo. Los enlaces de la vista previa MUST NOT abrir el navegador.

#### Scenario: Guardar desde la vista previa
- **WHEN** el usuario edita un `.md`, pasa a la vista previa y pulsa `Ctrl+S`
- **THEN** el fichero se guarda con el texto editado

#### Scenario: Buscar en la vista previa
- **WHEN** con la vista previa visible el usuario pulsa `Ctrl+F`
- **THEN** aparece un aviso y no se abre la barra de búsqueda
