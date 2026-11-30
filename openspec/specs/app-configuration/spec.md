# app-configuration Specification

## Purpose

Define qué ajustes persiste la aplicación entre sesiones, dónde los guarda, cómo los valida y cómo el usuario puede cambiarlos desde la interfaz.

## Requirements

### Requirement: Fichero de configuración
El sistema SHALL guardar la configuración en `config.json`, dentro del directorio de trabajo desde el que se lanza la aplicación, y SHALL crearlo la primera vez que se guarda un ajuste. El fichero MUST NOT formar parte del repositorio.

#### Scenario: Primer ajuste
- **WHEN** no existe `config.json` y el usuario cambia el delimitador CSV
- **THEN** se crea `config.json` en el directorio de trabajo con el nuevo delimitador

### Requirement: Valores por defecto ante configuración inválida
Si `config.json` no existe, no es JSON válido o no es un objeto, el sistema MUST arrancar con los valores por defecto sin mostrar errores. Por defecto: delimitador `,`, ancho de barra lateral 24 y ningún ancho de columna guardado. Cada campo inválido SHALL sustituirse por su valor por defecto sin afectar a los demás.

#### Scenario: JSON corrupto
- **WHEN** `config.json` contiene `{roto`
- **THEN** la aplicación arranca con delimitador `,` y barra lateral de 24 columnas

#### Scenario: Delimitador inválido
- **WHEN** `config.json` tiene `"csv": {"delimiter": ";;"}` y `"sidebar_width": 30`
- **THEN** el delimitador es `,` y la barra lateral mide 30

### Requirement: Delimitador CSV
El delimitador CSV configurado SHALL ser un único carácter (el tabulador incluido). Es el delimitador **por defecto**: se usa al abrir un CSV cuyo delimitador no se puede detectar del contenido y para los CSV nuevos. MUST NOT cambiar el delimitador de los CSV ya abiertos.

#### Scenario: Abrir con punto y coma
- **WHEN** el delimitador configurado es `;` y el usuario abre un fichero con `a;b`
- **THEN** la tabla muestra dos columnas `a` y `b`

#### Scenario: Valor por defecto en un fichero de una columna
- **WHEN** el delimitador configurado es `|` y el usuario abre un fichero que solo tiene una columna
- **THEN** ese fichero usa `|` como delimitador al guardarse

### Requirement: Ancho de la barra lateral
El ancho de la barra lateral SHALL guardarse como `sidebar_width`, limitado a entre 12 y 60. Un valor guardado fuera de ese rango SHALL ajustarse al límite más cercano al cargarlo.

#### Scenario: Valor fuera de rango
- **WHEN** `config.json` tiene `"sidebar_width": 200`
- **THEN** la barra lateral arranca con 60 columnas

### Requirement: Anchos de columna por fichero
Los anchos de columna CSV SHALL guardarse en `csv.column_widths`, indexados por la ruta absoluta del fichero, como listas de enteros. Las entradas que no sean listas de enteros SHALL descartarse al cargar.

#### Scenario: Entrada corrupta
- **WHEN** `csv.column_widths` contiene una entrada cuyo valor es `"ancho"`
- **THEN** esa entrada se ignora y el resto se conserva

### Requirement: Modal de ajustes
La paleta de comandos (`Ctrl+P`) SHALL ofrecer el comando "settings", que abre un diálogo para editar el delimitador CSV por defecto:
- El diálogo SHALL mostrar el tabulador como `\t` y SHALL aceptar `\t` escrito como valor para indicarlo.
- Cualquier otro valor (sin espacios alrededor) que no tenga exactamente un carácter SHALL producir un aviso y mantener el diálogo abierto.
- Si es válido, SHALL persistirlo y cerrar el diálogo.
- `Esc` o "Cancel" SHALL cerrar sin cambios.

#### Scenario: Guardar un delimitador válido
- **WHEN** el usuario abre "settings", escribe `;` y pulsa Enter
- **THEN** el diálogo se cierra y `config.json` contiene `"delimiter": ";"`

#### Scenario: Delimitador demasiado largo
- **WHEN** el usuario escribe `;;` y pulsa "Save"
- **THEN** se muestra el aviso "CSV delimiter must be a single character" y el diálogo sigue abierto

#### Scenario: Tabulador
- **WHEN** el usuario escribe `\t` y pulsa Enter
- **THEN** el diálogo se cierra, el delimitador por defecto pasa a ser el tabulador y, al volver a abrir "settings", el campo muestra `\t`

### Requirement: Escritura atómica de la configuración
Guardar `config.json` MUST reemplazarlo de forma atómica: si la escritura falla a mitad, `config.json` SHALL conservar íntegro su contenido anterior y la aplicación SHALL seguir funcionando con los valores que tiene en memoria.

#### Scenario: Fallo al guardar un ajuste
- **WHEN** guardar `config.json` falla a mitad de escritura al cambiar el ancho de la barra lateral
- **THEN** `config.json` conserva exactamente su contenido anterior y la aplicación no se cierra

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
