## MODIFIED Requirements

### Requirement: Fuente del tema
El sistema SHALL construir los estilos fusionando, en este orden, el tema por defecto integrado (inspirado en Dracula), el tema incluido que elige la clave `base` (`dracula` por defecto) y, si existe, el `theme.json` del usuario en el directorio de configuración del usuario (junto a `config.json`). Cada capa sobrescribe solo las claves que define; las ausentes conservan el valor de la capa anterior. Un `theme.json` en el directorio de trabajo MUST ignorarse.

#### Scenario: Tema parcial
- **WHEN** `theme.json` solo define `markdown.heading1`
- **THEN** `heading1` usa el valor del fichero y el resto de tokens usa los valores por defecto

#### Scenario: Tema de usuario
- **WHEN** el directorio de configuración contiene un `theme.json` con `{"markdown": {"heading1": "bold #00ff00"}}`
- **THEN** los encabezados h1 de los ficheros Markdown se muestran en negrita con `#00ff00`, y el resto de estilos coincide con el tema incluido elegido

#### Scenario: theme.json en el directorio de trabajo
- **WHEN** el directorio de trabajo contiene un `theme.json` con `{"base": "harbor"}` y el directorio de configuración no tiene `theme.json`
- **THEN** la aplicación arranca con los colores de `dracula`

### Requirement: Editar el tema
El comando "edit theme" de la paleta de comandos SHALL abrir en una pestaña el `theme.json` del usuario en el directorio de configuración. Si no existe, SHALL crearlo (y el directorio, si falta) con la sección `palette` completa y sus valores actuales. Si ya existe, MUST NOT modificarlo. SHALL avisar de que los cambios se aplican al reiniciar.

#### Scenario: Sin tema de usuario
- **WHEN** el directorio de configuración no tiene `theme.json` y el usuario ejecuta "edit theme"
- **THEN** se crea `theme.json` en el directorio de configuración con `palette` y los 14 colores por defecto, se abre en una pestaña y aparece un aviso de que los cambios se aplican al reiniciar

#### Scenario: Tema de usuario existente
- **WHEN** el directorio de configuración tiene un `theme.json` y el usuario ejecuta "edit theme"
- **THEN** se abre ese fichero sin cambiar su contenido

### Requirement: Elegir el tema
El comando "select theme" de la paleta de comandos SHALL listar los temas incluidos, marcando el actual. Al elegir uno, SHALL guardar su nombre en la clave `base` del `theme.json` del usuario en el directorio de configuración, creándolo (y el directorio, si falta) si no existe y conservando el resto de claves, y SHALL avisar de que se aplica al reiniciar. Si ese fichero define `palette`, SHALL avisar de que sus colores tienen prioridad sobre los del tema. Si el fichero no es un objeto JSON válido, MUST NOT modificarlo y SHALL mostrar un error.

#### Scenario: Sin tema de usuario
- **WHEN** no hay `theme.json` en el directorio de configuración y el usuario elige `harbor` con "select theme"
- **THEN** se crea `theme.json` en el directorio de configuración con `{"base": "harbor"}` y aparece un aviso de que el tema se aplica al reiniciar

#### Scenario: Conservar el resto
- **WHEN** el `theme.json` del usuario contiene `{"markdown": {"heading1": "bold #00ff00"}}` y el usuario elige `harbor`
- **THEN** el fichero contiene `base` `harbor` y conserva `markdown.heading1`

#### Scenario: Paleta propia
- **WHEN** el `theme.json` del usuario define `palette` y el usuario elige `harbor`
- **THEN** además del aviso de reinicio, aparece un aviso de que la paleta de `theme.json` tiene prioridad sobre los colores del tema

#### Scenario: Fichero inválido
- **WHEN** el `theme.json` del usuario contiene `{no es json` y el usuario elige `harbor`
- **THEN** el fichero no cambia y aparece un error
