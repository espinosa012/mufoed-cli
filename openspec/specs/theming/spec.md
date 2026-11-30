# theming Specification

## Purpose

Define de dónde se cargan los estilos de resaltado y de color de la aplicación, qué formatos de tema se aceptan y cómo se comporta el sistema cuando el tema falta o es inválido.

## Requirements

### Requirement: Fuente del tema
El sistema SHALL construir los estilos fusionando, en este orden, el tema por defecto integrado (inspirado en Dracula), el `theme.json` que se distribuye con la aplicación y, si existe, el `theme.json` del usuario en el directorio de trabajo (junto a `config.json`). Cada capa sobrescribe solo las claves que define; las ausentes conservan el valor de la capa anterior.

#### Scenario: Tema parcial
- **WHEN** `theme.json` solo define `markdown.heading1`
- **THEN** `heading1` usa el valor del fichero y el resto de tokens usa los valores por defecto

#### Scenario: Tema de usuario
- **WHEN** el directorio de trabajo contiene un `theme.json` con `{"markdown": {"heading1": "bold #00ff00"}}`
- **THEN** los encabezados h1 de los ficheros Markdown se muestran en negrita con `#00ff00`, y el resto de estilos coincide con el tema del paquete

### Requirement: Formato por ámbitos
El sistema SHALL aceptar un `theme.json` organizado en las secciones `common`, `markdown`, `json`, `python`, `shell`, `env` y `csv`, cada una con pares token → estilo. Las secciones desconocidas SHALL ignorarse.

#### Scenario: Sección markdown
- **WHEN** `theme.json` contiene `{"markdown": {"heading2": "bold #ffb86c"}}`
- **THEN** los encabezados h2 se muestran en negrita con color `#ffb86c`

### Requirement: Ámbito de cada lenguaje
Cada editor SHALL usar la sección `common` más la de su lenguaje, con prioridad para la del lenguaje:
- Markdown usa `markdown`, JSON usa `json`, Python usa `python`, Bash (`.sh`) usa `shell` y los ficheros env usan `env`.
- El resto de lenguajes solo usan `common`.

Un token definido en la sección de un lenguaje MUST NOT afectar a los demás.

#### Scenario: Un ámbito no afecta a otro lenguaje
- **WHEN** `common.boolean` vale `#ff79c6` y `json.boolean` vale `#50fa7b`
- **THEN** los booleanos se muestran en `#50fa7b` en un `.json` y en `#ff79c6` en un `.py`

### Requirement: Formato plano heredado
El sistema SHALL aceptar también un `theme.json` plano, sin secciones, con pares token → estilo en el nivel superior.

#### Scenario: Tema plano
- **WHEN** `theme.json` contiene `{"heading_1": "bold #ff79c6"}`
- **THEN** los encabezados h1 usan ese estilo

### Requirement: Alias de tokens
El sistema SHALL tratar como equivalentes estos alias:
- `h1`…`h6` y `heading_1`…`heading_6` equivalen a `heading1`…`heading6`, incluidas sus variantes `.marker`.
- `json.key` equivale a `json.label`.
- `json.value.null` equivale a `json.null`.
- `env.property` equivale a `env.key`.

#### Scenario: Alias de encabezado
- **WHEN** la sección `markdown` define `heading_3.marker`
- **THEN** el estilo se aplica al marcador `###` de los encabezados h3

### Requirement: Sintaxis de estilos
Cada estilo SHALL ser una cadena de palabras separadas por espacios. Cada palabra es un modificador (`bold`, `italic`, `underline`, `strike` o `strikethrough`, `dim`) o un color (nombre, `#rrggbb` o `$nombre` de la paleta), y `on <color>` fija el color de fondo.

#### Scenario: Estilo con fondo
- **WHEN** un token tiene el estilo `bold underline #282a36 on #f1fa8c`
- **THEN** se muestra en negrita y subrayado, con texto `#282a36` sobre fondo `#f1fa8c`

#### Scenario: Estilo con referencias
- **WHEN** un token tiene el estilo `italic $cyan`
- **THEN** se muestra en cursiva con el color `cyan` de la paleta

### Requirement: Colores de columnas CSV
`csv.column_colors` SHALL ser una lista de colores. Si no es una lista de cadenas, SHALL usarse la lista por defecto.

#### Scenario: Lista inválida
- **WHEN** `csv.column_colors` vale `"rojo"`
- **THEN** las columnas CSV usan la lista de colores por defecto

### Requirement: Colores de columnas inválidos
Los elementos de `csv.column_colors` que no sean colores válidos SHALL descartarse. Si no queda ninguno válido, SHALL usarse la lista de la capa anterior.

#### Scenario: Lista con un color inválido
- **WHEN** `csv.column_colors` vale `["#ff0000", "rojizo", "#00ff00"]`
- **THEN** las columnas CSV alternan entre `#ff0000` y `#00ff00`

### Requirement: Tema ausente o inválido
Si un `theme.json` no existe, no es JSON válido o no es un objeto, el sistema MUST ignorarlo sin mostrar errores y usar las capas restantes. Un estilo individual inválido (color desconocido o formato incorrecto) MUST ignorarse: ese token conserva el valor de la capa anterior y el resto del tema se aplica con normalidad. La aplicación MUST NOT dejar de arrancar ni de abrir ficheros por un tema inválido.

#### Scenario: JSON corrupto
- **WHEN** `theme.json` contiene `{no es json`
- **THEN** la aplicación arranca con el tema por defecto

#### Scenario: Color inválido
- **WHEN** el `theme.json` del usuario define `markdown.heading1` como `bold notacolor` y `markdown.heading2` como `bold #00ff00`
- **THEN** la aplicación abre ficheros Markdown sin errores, `heading1` mantiene su estilo anterior y `heading2` se muestra en `#00ff00`

### Requirement: Tema de la interfaz
La interfaz de la aplicación (barra lateral, pestañas, pie de atajos, barra de estado y diálogos) SHALL usar el tema oscuro `vg-notebook`, construido con los papeles de la sección `ui` resueltos con la paleta. Con la paleta y los papeles por defecto, sus colores SHALL coincidir con los del tema `dracula` de Textual.

#### Scenario: Arranque
- **WHEN** el usuario lanza la aplicación
- **THEN** el tema activo de la interfaz es `vg-notebook`, con `primary` `#bd93f9` y `background` `#282a36`

#### Scenario: Fondo de la interfaz
- **WHEN** el `theme.json` del usuario contiene `{"palette": {"background": "#101010"}}`
- **THEN** el color `background` del tema de la interfaz es `#101010`

### Requirement: Paleta de colores
El tema SHALL aceptar una sección `palette` con pares nombre → color `#rrggbb` (sin distinguir mayúsculas), tanto en el formato por ámbitos como en el plano. Las capas del tema SHALL fusionarse color a color, como los tokens. La paleta por defecto SHALL definir `background`, `surface`, `panel`, `current_line`, `selection`, `foreground`, `comment`, `cyan`, `green`, `orange`, `pink`, `purple`, `red` y `yellow` con los valores de Dracula. Se SHALL poder añadir nombres nuevos.

#### Scenario: Valores por defecto
- **WHEN** ningún `theme.json` define `palette`
- **THEN** `pink` vale `#ff79c6`, `background` vale `#282a36` y la aplicación se ve igual que antes de este cambio

#### Scenario: Cambiar un color
- **WHEN** el `theme.json` del usuario contiene `{"palette": {"pink": "#ff0000"}}`
- **THEN** los encabezados h1 de Markdown y las palabras clave de Python se muestran en `#ff0000`, y el resto de colores de la paleta conserva su valor por defecto

#### Scenario: Color nuevo
- **WHEN** el `theme.json` del usuario contiene `{"palette": {"teal": "#008080"}, "markdown": {"heading2": "bold $teal"}}`
- **THEN** los encabezados h2 de Markdown se muestran en negrita con `#008080`

### Requirement: Referencias a la paleta
En un estilo, `$nombre` SHALL usarse como color del texto o, tras `on`, como color de fondo, con el valor final de la paleta después de fusionar todas las capas. Los elementos de `csv.column_colors` SHALL aceptar también `$nombre`. El `theme.json` del paquete SHALL expresar todos sus colores como referencias a la paleta.

#### Scenario: Referencia con fondo
- **WHEN** la paleta define `yellow` como `#f1fa8c` y `background` como `#282a36`, y un token vale `bold $background on $yellow`
- **THEN** el token se muestra en negrita con texto `#282a36` sobre fondo `#f1fa8c`

#### Scenario: La capa del usuario cambia el tema del paquete
- **WHEN** el `theme.json` del usuario solo contiene `{"palette": {"comment": "#888888"}}`
- **THEN** los comentarios de Python y los marcadores `#` de los encabezados Markdown se muestran en `#888888`

#### Scenario: Colores de columna con referencias
- **WHEN** `csv.column_colors` vale `["$red", "$green"]`
- **THEN** las columnas CSV alternan entre el `red` y el `green` de la paleta

### Requirement: Paleta inválida
Un color de la paleta que no sea `#rrggbb` MUST ignorarse y conservar el valor de la capa anterior. Una sección `palette` que no sea un objeto MUST ignorarse. Un estilo que referencia un nombre que no está en la paleta MUST tratarse como estilo inválido: el token conserva el valor de la capa anterior. La aplicación MUST NOT dejar de arrancar ni de abrir ficheros por ello.

#### Scenario: Hex mal escrito
- **WHEN** el `theme.json` del usuario contiene `{"palette": {"pink": "#ff00", "green": "#00ff00"}}`
- **THEN** `pink` conserva `#ff79c6` y `green` vale `#00ff00`

#### Scenario: Referencia desconocida
- **WHEN** el `theme.json` del usuario define `markdown.heading1` como `bold $nocolor`
- **THEN** la aplicación abre ficheros Markdown sin errores y `heading1` mantiene su estilo anterior

### Requirement: Colores base del editor
El fondo y el texto del editor SHALL usar `background` y `foreground`; los números de línea, `comment` sobre `background`; el cursor, `background` sobre `foreground`; la línea del cursor, `current_line`; la selección y la pareja de corchetes, `selection`. Todos SHALL tomarse de la paleta.

#### Scenario: Fondo del editor
- **WHEN** el `theme.json` del usuario contiene `{"palette": {"background": "#101010"}}`
- **THEN** el fondo de los editores de texto es `#101010`

### Requirement: Papeles de la interfaz
El tema SHALL aceptar una sección `ui` que asigna a los papeles `primary`, `secondary`, `accent`, `warning`, `error`, `success`, `foreground`, `background`, `surface` y `panel` un `$nombre` de la paleta o un `#rrggbb`. Por defecto SHALL usarse `$purple`, `$comment`, `$pink`, `$orange`, `$red`, `$green`, `$foreground`, `$background`, `$surface` y `$panel`. Un valor inválido o un papel desconocido MUST ignorarse.

#### Scenario: Acento propio
- **WHEN** el `theme.json` del usuario contiene `{"ui": {"accent": "$cyan"}}`
- **THEN** el color `accent` de la interfaz es el `cyan` de la paleta y los demás papeles conservan su valor por defecto

#### Scenario: Papel inválido
- **WHEN** el `theme.json` del usuario contiene `{"ui": {"primary": "$nocolor"}}`
- **THEN** la aplicación arranca y `primary` usa el `purple` de la paleta

### Requirement: Colores del explorador
Las marcas de git del explorador SHALL usar colores de la paleta: `M` en `yellow`, `A` en `green`, `?` en `green` atenuado, `U` en `red` y negrita, y `R` en `cyan`. La parte resaltada por el filtro del explorador SHALL mostrarse en `yellow` y negrita.

#### Scenario: Marca de modificado
- **WHEN** la paleta define `yellow` como `#ffff00` y un fichero está modificado en git
- **THEN** su marca `M` se muestra en `#ffff00`

### Requirement: Editar el tema
El comando "edit theme" de la paleta de comandos SHALL abrir en una pestaña el `theme.json` del usuario en el directorio de trabajo. Si no existe, SHALL crearlo con la sección `palette` completa y sus valores actuales. Si ya existe, MUST NOT modificarlo. SHALL avisar de que los cambios se aplican al reiniciar.

#### Scenario: Sin tema de usuario
- **WHEN** el directorio de trabajo no tiene `theme.json` y el usuario ejecuta "edit theme"
- **THEN** se crea `theme.json` con `palette` y los 14 colores por defecto, se abre en una pestaña y aparece un aviso de que los cambios se aplican al reiniciar

#### Scenario: Tema de usuario existente
- **WHEN** el directorio de trabajo tiene un `theme.json` y el usuario ejecuta "edit theme"
- **THEN** se abre ese fichero sin cambiar su contenido
