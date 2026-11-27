# theming Specification

## Purpose

Define de dónde se cargan los estilos de resaltado y de color de la aplicación, qué formatos de tema se aceptan y cómo se comporta el sistema cuando el tema falta o es inválido.

## Requirements

### Requirement: Fuente del tema
El sistema SHALL cargar los estilos desde el fichero `theme.json` que se distribuye con la aplicación, combinándolos sobre un tema por defecto integrado inspirado en Dracula. Las claves ausentes en `theme.json` SHALL tomar el valor por defecto.

#### Scenario: Tema parcial
- **WHEN** `theme.json` solo define `markdown.heading1`
- **THEN** `heading1` usa el valor del fichero y el resto de tokens usa los valores por defecto

### Requirement: Formato por ámbitos
El sistema SHALL aceptar un `theme.json` organizado en las secciones `common`, `markdown`, `json`, `python`, `shell`, `env` y `csv`, cada una con pares token → estilo. Las secciones desconocidas SHALL ignorarse.

#### Scenario: Sección markdown
- **WHEN** `theme.json` contiene `{"markdown": {"heading2": "bold #ffb86c"}}`
- **THEN** los encabezados h2 se muestran en negrita con color `#ffb86c`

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
Cada estilo SHALL ser una cadena de palabras separadas por espacios. Cada palabra es un modificador (`bold`, `italic`, `underline`, `strike` o `strikethrough`, `dim`) o un color (nombre o `#rrggbb`), y `on <color>` fija el color de fondo.

#### Scenario: Estilo con fondo
- **WHEN** un token tiene el estilo `bold underline #282a36 on #f1fa8c`
- **THEN** se muestra en negrita y subrayado, con texto `#282a36` sobre fondo `#f1fa8c`

### Requirement: Colores de columnas CSV
`csv.column_colors` SHALL ser una lista de colores. Si no es una lista de cadenas, SHALL usarse la lista por defecto.

#### Scenario: Lista inválida
- **WHEN** `csv.column_colors` vale `"rojo"`
- **THEN** las columnas CSV usan la lista de colores por defecto

### Requirement: Tema ausente o inválido
Si `theme.json` no existe, no es JSON válido o no es un objeto, el sistema MUST usar el tema por defecto completo sin mostrar errores.

#### Scenario: JSON corrupto
- **WHEN** `theme.json` contiene `{no es json`
- **THEN** la aplicación arranca con el tema por defecto
