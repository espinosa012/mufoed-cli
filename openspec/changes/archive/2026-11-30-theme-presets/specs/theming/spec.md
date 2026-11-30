## ADDED Requirements

### Requirement: Temas incluidos
La aplicación SHALL incluir los temas `dracula` y `harbor`. Cada uno SHALL definir los 14 colores de la paleta, los papeles de `ui` y los tokens de todas las secciones, con los colores fuera de `palette` expresados como referencias `$nombre`. `dracula` SHALL conservar los colores del tema actual. `harbor` SHALL usar `#002b5b` de fondo, `#2d4059` para paneles y selección, `#f07b3f` y `#ea5455` como acentos y `#f9f5eb` para el texto.

#### Scenario: Paleta de harbor
- **WHEN** se carga el tema `harbor` sin `theme.json` del usuario
- **THEN** la paleta tiene `background` `#002b5b`, `panel` `#2d4059`, `orange` `#f07b3f`, `pink` y `red` `#ea5455` y `foreground` `#f9f5eb`, y el `primary` de la interfaz es `#f07b3f`

#### Scenario: Temas completos
- **WHEN** se revisan los temas incluidos
- **THEN** cada uno define los 14 colores de la paleta con `#rrggbb`, y todos sus tokens se resuelven sin errores

### Requirement: Tema base
La clave `base` del `theme.json` del usuario SHALL elegir el tema incluido que forma la capa del paquete. El resto del fichero SHALL aplicarse encima. Si `base` falta, no es una cadena o no es el nombre de un tema incluido, SHALL usarse `dracula`, sin mostrar errores.

#### Scenario: Elegir harbor
- **WHEN** el `theme.json` del usuario contiene `{"base": "harbor"}`
- **THEN** el fondo del editor y el de la interfaz son `#002b5b` y los encabezados h1 de Markdown se muestran en `#ea5455`

#### Scenario: Base y paleta del usuario
- **WHEN** el `theme.json` del usuario contiene `{"base": "harbor", "palette": {"pink": "#ff0000"}}`
- **THEN** los encabezados h1 se muestran en `#ff0000` y el fondo del editor es `#002b5b`

#### Scenario: Tema desconocido
- **WHEN** el `theme.json` del usuario contiene `{"base": "nope"}`
- **THEN** la aplicación arranca con los colores de `dracula`

### Requirement: Elegir el tema
El comando "select theme" de la paleta de comandos SHALL listar los temas incluidos, marcando el actual. Al elegir uno, SHALL guardar su nombre en la clave `base` del `theme.json` del usuario, creándolo si no existe y conservando el resto de claves, y SHALL avisar de que se aplica al reiniciar. Si ese fichero define `palette`, SHALL avisar de que sus colores tienen prioridad sobre los del tema. Si el fichero no es un objeto JSON válido, MUST NOT modificarlo y SHALL mostrar un error.

#### Scenario: Sin tema de usuario
- **WHEN** no hay `theme.json` en el directorio de trabajo y el usuario elige `harbor` con "select theme"
- **THEN** se crea `theme.json` con `{"base": "harbor"}` y aparece un aviso de que el tema se aplica al reiniciar

#### Scenario: Conservar el resto
- **WHEN** el `theme.json` del usuario contiene `{"markdown": {"heading1": "bold #00ff00"}}` y el usuario elige `harbor`
- **THEN** el fichero contiene `base` `harbor` y conserva `markdown.heading1`

#### Scenario: Paleta propia
- **WHEN** el `theme.json` del usuario define `palette` y el usuario elige `harbor`
- **THEN** además del aviso de reinicio, aparece un aviso de que la paleta de `theme.json` tiene prioridad sobre los colores del tema

#### Scenario: Fichero inválido
- **WHEN** el `theme.json` del usuario contiene `{no es json` y el usuario elige `harbor`
- **THEN** el fichero no cambia y aparece un error

## MODIFIED Requirements

### Requirement: Fuente del tema
El sistema SHALL construir los estilos fusionando, en este orden, el tema por defecto integrado (inspirado en Dracula), el tema incluido que elige la clave `base` (`dracula` por defecto) y, si existe, el `theme.json` del usuario en el directorio de trabajo (junto a `config.json`). Cada capa sobrescribe solo las claves que define; las ausentes conservan el valor de la capa anterior.

#### Scenario: Tema parcial
- **WHEN** `theme.json` solo define `markdown.heading1`
- **THEN** `heading1` usa el valor del fichero y el resto de tokens usa los valores por defecto

#### Scenario: Tema de usuario
- **WHEN** el directorio de trabajo contiene un `theme.json` con `{"markdown": {"heading1": "bold #00ff00"}}`
- **THEN** los encabezados h1 de los ficheros Markdown se muestran en negrita con `#00ff00`, y el resto de estilos coincide con el tema incluido elegido

### Requirement: Referencias a la paleta
En un estilo, `$nombre` SHALL usarse como color del texto o, tras `on`, como color de fondo, con el valor final de la paleta después de fusionar todas las capas. Los elementos de `csv.column_colors` SHALL aceptar también `$nombre`. Cada tema incluido SHALL expresar todos sus colores fuera de `palette` como referencias a la paleta.

#### Scenario: Referencia con fondo
- **WHEN** la paleta define `yellow` como `#f1fa8c` y `background` como `#282a36`, y un token vale `bold $background on $yellow`
- **THEN** el token se muestra en negrita con texto `#282a36` sobre fondo `#f1fa8c`

#### Scenario: La capa del usuario cambia el tema del paquete
- **WHEN** el `theme.json` del usuario solo contiene `{"palette": {"comment": "#888888"}}`
- **THEN** los comentarios de Python y los marcadores `#` de los encabezados Markdown se muestran en `#888888`

#### Scenario: Colores de columna con referencias
- **WHEN** `csv.column_colors` vale `["$red", "$green"]`
- **THEN** las columnas CSV alternan entre el `red` y el `green` de la paleta
