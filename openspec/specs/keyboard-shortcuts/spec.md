# keyboard-shortcuts Specification

## Purpose

Define cómo se interpretan y se nombran los atajos de teclado según el sistema operativo y lo que el terminal es capaz de enviar, para que cada atajo tenga una forma de usarse en cualquier terminal.

## Requirements

### Requirement: Option equivale a Alt en macOS
En macOS, cada atajo `Alt+<letra>` SHALL funcionar también con `Option+<letra>`, tanto si el terminal envía `Alt` como si envía el carácter que escribe `Option` (distribuciones US, ABC, británica, española, latinoamericana y portuguesa): `π` para `Alt+P`, `Ω` para `Alt+Z`, `ç` o `©` para `Alt+C` y `å` para `Alt+A`. Cuando ese carácter ejecuta el atajo, MUST NOT insertarse en el texto.

#### Scenario: Vista dividida con Option en macOS
- **WHEN** en macOS el usuario está en un `.md` y el terminal envía `π` al pulsar `Option+P`
- **THEN** se muestra la vista dividida y el texto no contiene `π`

#### Scenario: Ajuste de línea con Option en macOS
- **WHEN** en macOS el usuario pulsa `Option+Z` en un `.py` y el terminal envía `Ω`
- **THEN** el ajuste de línea cambia, aparece `Word wrap on` y el texto no cambia

#### Scenario: Mayúsculas con Option en la barra de búsqueda
- **WHEN** en macOS, con la barra de búsqueda abierta sobre `Uno uno` y buscando `uno`, el terminal envía `©` (o `ç`)
- **THEN** la búsqueda pasa a distinguir mayúsculas, hay 1 coincidencia y el campo de búsqueda sigue siendo `uno`

### Requirement: Caracteres de Option que se escriben como texto
Fuera de macOS, los caracteres de `Option` del requisito anterior SHALL escribirse como texto normal y MUST NOT ejecutar atajos. Si `keybindings` en `config.json` asigna teclas a uno de esos atajos, SHALL usarse solo lo configurado, sin el carácter de `Option`, que SHALL volver a escribirse como texto.

#### Scenario: Fuera de macOS se escribe el carácter
- **WHEN** en Linux el usuario escribe `π` en un `.md`
- **THEN** el texto contiene `π` y no se muestra la vista dividida

#### Scenario: Atajo configurado por el usuario
- **WHEN** en macOS `config.json` tiene `"keybindings": {"toggle_split_preview": "alt+p"}` y el usuario escribe `π` en un `.md`
- **THEN** el texto contiene `π` y no se muestra la vista dividida

### Requirement: Nombres de los atajos según el sistema
En macOS, el pie de atajos SHALL nombrar la tecla `Alt` como `Option` (por ejemplo `Option+Tab`). En el resto de sistemas SHALL nombrarla `Alt`.

#### Scenario: Pie de atajos en macOS
- **WHEN** la app arranca en macOS
- **THEN** el pie de atajos muestra `Option+Tab` para cambiar el foco

#### Scenario: Pie de atajos en Linux
- **WHEN** la app arranca en Linux
- **THEN** el pie de atajos muestra `Alt+Tab` para cambiar el foco

### Requirement: Alternativas a los atajos que no envían todos los terminales
Cada acción cuyo atajo no envían todos los terminales SHALL tener otra forma de usarse desde cualquier terminal:
- alternar la vista (`Ctrl+,`) SHALL funcionar también con `Ctrl+T` y con el comando "toggle view" de la paleta;
- cambiar el foco (`Alt+Tab`) SHALL estar disponible como comando "toggle focus";
- insertar una fila en la tabla CSV (`Alt+Enter`) SHALL estar disponible como comando "insert row".

El pie de atajos SHALL mostrar `Ctrl+T` para alternar la vista.

#### Scenario: Ctrl+T en un terminal sin Ctrl+,
- **WHEN** el usuario pulsa `Ctrl+T` en un `.md`
- **THEN** se muestra la vista previa renderizada, igual que con `Ctrl+,`

#### Scenario: Cambiar el foco desde la paleta
- **WHEN** el foco está en un editor y el usuario elige "toggle focus" en la paleta
- **THEN** el foco pasa a la barra lateral
