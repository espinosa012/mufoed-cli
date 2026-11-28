# Spec Delta

## MODIFIED Requirements

### Requirement: Fuente del tema
El sistema SHALL construir los estilos fusionando, en este orden, el tema por defecto integrado (inspirado en Dracula), el `theme.json` que se distribuye con la aplicación y, si existe, el `theme.json` del usuario en el directorio de trabajo (junto a `config.json`). Cada capa sobrescribe solo las claves que define; las ausentes conservan el valor de la capa anterior.

#### Scenario: Tema parcial
- **WHEN** `theme.json` solo define `markdown.heading1`
- **THEN** `heading1` usa el valor del fichero y el resto de tokens usa los valores por defecto

#### Scenario: Tema de usuario
- **WHEN** el directorio de trabajo contiene un `theme.json` con `{"markdown": {"heading1": "bold #00ff00"}}`
- **THEN** los encabezados h1 de los ficheros Markdown se muestran en negrita con `#00ff00`, y el resto de estilos coincide con el tema del paquete

### Requirement: Formato por ámbitos
El sistema SHALL aceptar un `theme.json` organizado en las secciones `common`, `markdown`, `json`, `python`, `shell`, `env` y `csv`, cada una con pares token → estilo. Las secciones desconocidas SHALL ignorarse. Cada editor SHALL usar la sección `common` más la de su lenguaje, con prioridad para la del lenguaje:
- Markdown usa `markdown`, JSON usa `json`, Python usa `python`, Bash (`.sh`) usa `shell` y los ficheros env usan `env`.
- El resto de lenguajes solo usan `common`.

Un token definido en la sección de un lenguaje MUST NOT afectar a los demás.

#### Scenario: Sección markdown
- **WHEN** `theme.json` contiene `{"markdown": {"heading2": "bold #ffb86c"}}`
- **THEN** los encabezados h2 se muestran en negrita con color `#ffb86c`

#### Scenario: Un ámbito no afecta a otro lenguaje
- **WHEN** `common.boolean` vale `#ff79c6` y `json.boolean` vale `#50fa7b`
- **THEN** los booleanos se muestran en `#50fa7b` en un `.json` y en `#ff79c6` en un `.py`

### Requirement: Tema ausente o inválido
Si un `theme.json` no existe, no es JSON válido o no es un objeto, el sistema MUST ignorarlo sin mostrar errores y usar las capas restantes. Un estilo individual inválido (color desconocido o formato incorrecto) MUST ignorarse: ese token conserva el valor de la capa anterior y el resto del tema se aplica con normalidad. La aplicación MUST NOT dejar de arrancar ni de abrir ficheros por un tema inválido.

#### Scenario: JSON corrupto
- **WHEN** `theme.json` contiene `{no es json`
- **THEN** la aplicación arranca con el tema por defecto

#### Scenario: Color inválido
- **WHEN** el `theme.json` del usuario define `markdown.heading1` como `bold notacolor` y `markdown.heading2` como `bold #00ff00`
- **THEN** la aplicación abre ficheros Markdown sin errores, `heading1` mantiene su estilo anterior y `heading2` se muestra en `#00ff00`

## ADDED Requirements

### Requirement: Colores de columnas inválidos
Los elementos de `csv.column_colors` que no sean colores válidos SHALL descartarse. Si no queda ninguno válido, SHALL usarse la lista de la capa anterior.

#### Scenario: Lista con un color inválido
- **WHEN** `csv.column_colors` vale `["#ff0000", "rojizo", "#00ff00"]`
- **THEN** las columnas CSV alternan entre `#ff0000` y `#00ff00`

### Requirement: Tema de la interfaz
La interfaz de la aplicación (barra lateral, pestañas, pie de atajos, barra de estado y diálogos) SHALL usar el tema `dracula` integrado en Textual, a juego con los colores del editor.

#### Scenario: Arranque
- **WHEN** el usuario lanza la aplicación
- **THEN** el tema activo de la interfaz es `dracula`
