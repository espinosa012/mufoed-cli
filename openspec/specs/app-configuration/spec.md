# app-configuration Specification

## Purpose

Define qué ajustes persiste la aplicación entre sesiones, dónde los guarda, cómo los valida y cómo el usuario puede cambiarlos desde la interfaz.

## Requirements

### Requirement: Fichero de configuración
El sistema SHALL guardar la configuración en `config.json` dentro del directorio de configuración del usuario, y SHALL crear el fichero (y el directorio, si falta) la primera vez que se guarda un ajuste. El directorio de configuración SHALL ser, por orden:
- el valor de la variable de entorno `MUFOED_CLI_CONFIG_DIR`, si está definida y no está vacía;
- si no, `mufoed-cli` dentro de `XDG_CONFIG_HOME`, si está definida, no está vacía y es una ruta absoluta;
- si no, `~/.config/mufoed-cli`, en cualquier sistema operativo.

El directorio desde el que se lanza la app MUST NOT influir en qué configuración se usa: un `config.json` en el directorio de trabajo MUST ignorarse.

#### Scenario: Primer ajuste
- **WHEN** no existe `~/.config/mufoed-cli/config.json`, ninguna de las variables está definida y el usuario cambia el delimitador CSV
- **THEN** se crea `~/.config/mufoed-cli/config.json` con el nuevo delimitador

#### Scenario: Misma configuración en cualquier carpeta
- **WHEN** el usuario cambia el ancho de la barra lateral a 30 lanzando la app en `~/a` y después la lanza en `~/b`
- **THEN** en `~/b` la barra lateral mide 30

#### Scenario: config.json en el directorio de trabajo
- **WHEN** la app se lanza en una carpeta que contiene un `config.json` con `"sidebar_width": 50` y la configuración del usuario no define `sidebar_width`
- **THEN** la barra lateral mide 24 y ese `config.json` no cambia

#### Scenario: XDG_CONFIG_HOME
- **WHEN** `XDG_CONFIG_HOME` es `/tmp/xdg`, `MUFOED_CLI_CONFIG_DIR` no está definida y el usuario cambia un ajuste
- **THEN** el ajuste se guarda en `/tmp/xdg/mufoed-cli/config.json`

#### Scenario: Variable propia
- **WHEN** `MUFOED_CLI_CONFIG_DIR` es `/tmp/vgc` y `XDG_CONFIG_HOME` también está definida
- **THEN** la configuración se lee y se guarda en `/tmp/vgc/config.json`

#### Scenario: XDG_CONFIG_HOME relativa
- **WHEN** `XDG_CONFIG_HOME` es `config` (ruta relativa) y `MUFOED_CLI_CONFIG_DIR` no está definida
- **THEN** se usa `~/.config/mufoed-cli`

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

### Requirement: Guardado compartido entre instancias
Al guardar un ajuste, el sistema SHALL partir del `config.json` actual en disco y cambiar solo ese ajuste (en la sesión, solo la carpeta raíz de la instancia; en los anchos CSV, solo el fichero afectado; en los recientes, añadir al principio de la lista en disco), para conservar lo que otra instancia guardó. Si el fichero en disco no es JSON válido, SHALL partir de los valores en memoria.

#### Scenario: Fichero en disco corrupto
- **WHEN** otro programa deja `config.json` como `{roto` y la app cambia el delimitador a `;`
- **THEN** `config.json` es JSON válido con el delimitador `;` y el resto de ajustes que la app tenía en memoria

#### Scenario: Sesiones de dos carpetas
- **WHEN** una instancia en `~/a` y otra en `~/b` están abiertas a la vez, y se sale primero de la de `~/a` y luego de la de `~/b`
- **THEN** `config.json` guarda la sesión de `~/a` y la de `~/b`

#### Scenario: Ajuste de otra instancia
- **WHEN** la instancia A cambia el delimitador a `;` mientras la instancia B está abierta, y después B cambia el ancho de la barra lateral
- **THEN** `config.json` tiene el delimitador `;` y el ancho nuevo

#### Scenario: Recientes de dos instancias
- **WHEN** la instancia A abre `x.md` y después la instancia B, abierta antes, abre `y.md`
- **THEN** los recientes empiezan por `y.md`, seguido de `x.md`
