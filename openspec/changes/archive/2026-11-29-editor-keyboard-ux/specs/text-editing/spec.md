# Spec Delta

## ADDED Requirements

### Requirement: Escape en el editor
`Escape` en el editor SHALL quitar la selección si la hay, dejando el cursor en el extremo donde estaba. Sin selección, `Escape` MUST NOT tener efecto. En ningún caso `Escape` MUST mover el foco fuera del editor.

#### Scenario: Escape con selección
- **WHEN** la palabra `hola` está seleccionada con el cursor al final y el usuario pulsa `Escape`
- **THEN** no queda nada seleccionado, el cursor sigue tras `hola` y el foco sigue en el editor

#### Scenario: Escape sin selección
- **WHEN** no hay selección y el usuario pulsa `Escape`
- **THEN** el texto, el cursor y el foco no cambian

### Requirement: Selección por páginas
`Shift+RePág` y `Shift+AvPág` SHALL extender la selección una página hacia arriba o hacia abajo, moviendo el cursor como lo hacen `RePág` y `AvPág`.

#### Scenario: Seleccionar una página hacia abajo
- **WHEN** el cursor está en la línea 1 de un fichero de 200 líneas y el usuario pulsa `Shift+AvPág`
- **THEN** la selección va desde el inicio de la línea 1 hasta la nueva posición del cursor, varias líneas más abajo

#### Scenario: Volver una página hacia arriba
- **WHEN** después el usuario pulsa `Shift+RePág`
- **THEN** la selección se reduce de nuevo hacia el punto de partida
