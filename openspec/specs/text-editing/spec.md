# text-editing Specification

## Purpose

Define el comportamiento del editor de texto: atajos de edición, selección y navegación, integración con el portapapeles del sistema y modos según el tipo de fichero.

## Requirements

### Requirement: Presentación del editor
El editor SHALL mostrar números de línea, un cursor sin parpadeo y el tema de color de la aplicación.

#### Scenario: Abrir un fichero de texto
- **WHEN** el usuario abre `a.txt`
- **THEN** el editor muestra el contenido con números de línea en el margen

### Requirement: Tab sangra
`Tab` en el editor SHALL insertar sangrado de 4 espacios y MUST NOT mover el foco a otro widget.

#### Scenario: Tab al inicio de línea
- **WHEN** el cursor está al inicio de una línea vacía y el usuario pulsa `Tab`
- **THEN** la línea contiene 4 espacios y el foco sigue en el editor

### Requirement: Navegación y selección por palabras
`Ctrl+←/→` y `Alt+←/→` SHALL mover el cursor por palabras, y con `Shift` añadido SHALL extender la selección por palabras. `Shift+flechas` SHALL extender la selección por carácter o línea.

#### Scenario: Seleccionar una palabra a la derecha
- **WHEN** el cursor está al inicio de `hola mundo` y el usuario pulsa `Ctrl+Shift+→`
- **THEN** queda seleccionada la palabra `hola`

### Requirement: Borrado por palabras
`Ctrl+Backspace` y `Alt+Backspace` SHALL borrar la palabra a la izquierda del cursor. `Ctrl+Delete` y `Alt+Delete` SHALL borrar la palabra a la derecha.

#### Scenario: Borrar palabra a la izquierda
- **WHEN** el cursor está al final de `hola mundo` y el usuario pulsa `Alt+Backspace`
- **THEN** la línea queda como `hola `

### Requirement: Seleccionar todo, deshacer y rehacer
`Ctrl+A` (y `Super+A`) SHALL seleccionar todo el documento. `Ctrl+Z` SHALL deshacer y `Ctrl+Y` SHALL rehacer.

#### Scenario: Deshacer una escritura
- **WHEN** el usuario escribe `abc` y pulsa `Ctrl+Z`
- **THEN** el texto escrito desaparece

### Requirement: Duplicar selección o línea
`Ctrl+D` SHALL duplicar el texto seleccionado justo a continuación y seleccionar la copia. Sin selección, SHALL duplicar la línea actual debajo y mover el cursor a la copia, en la misma columna.

#### Scenario: Duplicar línea
- **WHEN** el cursor está en la columna 2 de la línea `abc` sin selección y el usuario pulsa `Ctrl+D`
- **THEN** hay dos líneas `abc` y el cursor está en la columna 2 de la segunda

#### Scenario: Duplicar selección
- **WHEN** `ab` está seleccionado en `abc` y el usuario pulsa `Ctrl+D`
- **THEN** la línea queda `ababc` y la selección cubre la segunda `ab`

### Requirement: Portapapeles del sistema
Copiar, cortar y pegar (`Ctrl+C/X/V`, y `Super+C/X/V` en macOS) SHALL usar el portapapeles del sistema. Si no hay portapapeles disponible, SHALL usar el portapapeles interno de la aplicación sin fallar.

#### Scenario: Copiar al sistema
- **WHEN** el usuario selecciona `hola` y pulsa `Ctrl+C`
- **THEN** el portapapeles del sistema contiene `hola`

#### Scenario: Pegar reemplaza la selección
- **WHEN** el portapapeles contiene `adiós`, `hola` está seleccionado y el usuario pulsa `Ctrl+V`
- **THEN** `hola` se sustituye por `adiós`

#### Scenario: Sin portapapeles del sistema
- **WHEN** el portapapeles del sistema no está disponible y el usuario corta una selección
- **THEN** el texto se corta del documento sin mostrar errores

### Requirement: Modo Markdown
Los ficheros `.md` SHALL abrirse siempre en modo Markdown, con colores distintos para cada nivel de encabezado (h1–h6) y estilos para marcadores de lista, enlaces, código y escapes.

#### Scenario: Encabezados con color por nivel
- **WHEN** el usuario abre un `.md` con líneas `# A` y `## B`
- **THEN** `A` y `B` se muestran con los estilos `heading1` y `heading2` del tema

### Requirement: Modo env
Los ficheros llamados `.env`, que empiecen por `.env.` o que terminen en `.env` SHALL abrirse en modo env, que resalta claves, cadenas, números y comentarios.

#### Scenario: Detección por nombre
- **WHEN** el usuario abre `.env.local` o `prod.env`
- **THEN** el editor usa el modo env

### Requirement: Detección de lenguaje por extensión
El editor SHALL elegir el resaltado según la extensión: `.py` python, `.json` json, `.toml` toml, `.yaml`/`.yml` yaml, `.html` html, `.css` css, `.js` javascript, `.ts` typescript, `.sh` bash, `.sql` sql. Otras extensiones SHALL abrirse como texto plano.

#### Scenario: Fichero Python
- **WHEN** el usuario abre `script.py`
- **THEN** el editor usa resaltado python

#### Scenario: Extensión desconocida
- **WHEN** el usuario abre `datos.xyz`
- **THEN** el editor muestra el contenido sin resaltado

### Requirement: Lenguaje tras guardar con nombre
Al guardar un fichero sin título con una extensión reconocida, el editor SHALL pasar al lenguaje correspondiente sin mover el cursor.

#### Scenario: Guardar como Python
- **WHEN** el usuario guarda `untitled-1` como `s.py`
- **THEN** el editor pasa a resaltado python y el cursor sigue en su posición

### Requirement: PDF de solo lectura
Los ficheros `.pdf` SHALL abrirse en un editor de solo lectura con el texto extraído de cada página, precedido de un marcador `--- Page N ---` y separado por una línea en blanco. Un PDF cifrado o ilegible SHALL mostrar un diálogo informativo con el motivo, sin abrir pestaña.

#### Scenario: PDF de dos páginas
- **WHEN** el usuario abre un PDF de dos páginas
- **THEN** el editor muestra `--- Page 1 ---`, el texto de la página 1, una línea en blanco, `--- Page 2 ---` y el texto de la página 2, y no admite edición

#### Scenario: PDF cifrado
- **WHEN** el usuario abre un PDF protegido con contraseña
- **THEN** aparece un diálogo indicando que el fichero está cifrado y no se crea ninguna pestaña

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

### Requirement: Ajuste de línea
`Alt+Z` (o el comando "toggle word wrap") SHALL activar o desactivar el ajuste de línea visual en la pestaña de texto activa, también en la vista de texto del CSV, sin cambiar el texto, y avisar con `Word wrap on` / `Word wrap off`. Por defecto el ajuste SHALL estar activado en Markdown y texto plano, y desactivado en el resto de lenguajes y en la vista de texto del CSV.

#### Scenario: Markdown se ajusta por defecto
- **WHEN** el usuario abre un `.md` con una línea más ancha que el editor
- **THEN** la línea se ve partida en varias filas y no hace falta desplazarse en horizontal

#### Scenario: Desactivar en Markdown
- **WHEN** en ese `.md` el usuario pulsa `Alt+Z`
- **THEN** la línea se ve en una sola fila, aparece `Word wrap off` y el texto no cambia

#### Scenario: Código sin ajuste
- **WHEN** el usuario abre un `.py`
- **THEN** el ajuste está desactivado, y `Alt+Z` lo activa

### Requirement: Extracción de PDF en segundo plano
Al abrir un PDF que no está abierto, el sistema SHALL extraer su texto sin bloquear la interfaz, SHALL avisar con `Reading <nombre>…` y SHALL abrir la pestaña al terminar. Mientras se extrae un PDF, volver a pedirlo MUST NOT lanzar otra extracción ni crear una segunda pestaña.

#### Scenario: La interfaz responde durante la extracción
- **WHEN** el usuario abre `doc.pdf`, cuya extracción tarda, y mientras tanto escribe en otra pestaña
- **THEN** aparece el aviso `Reading doc.pdf…`, lo escrito llega a la otra pestaña antes de que termine la extracción, y al terminar se abre la pestaña `doc.pdf` de solo lectura

#### Scenario: Pedirlo dos veces
- **WHEN** el usuario pide abrir `doc.pdf` dos veces antes de que termine la extracción
- **THEN** el texto se extrae una sola vez y solo existe una pestaña `doc.pdf`
