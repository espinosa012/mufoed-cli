# Spec Delta

## MODIFIED Requirements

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
