# editing-assistants Specification

## Purpose

Define las ayudas de escritura que el editor aplica automáticamente según el lenguaje del fichero: auto-cierre de pares, listas y bloques de código en Markdown, y asistencias para JSON y `.env`.

## Requirements

### Requirement: Sin asistencias en solo lectura
Los editores de solo lectura MUST NOT aplicar ninguna asistencia de escritura.

#### Scenario: PDF abierto
- **WHEN** el usuario pulsa `(` en la pestaña de un PDF
- **THEN** el documento no cambia

### Requirement: Auto-cierre de pares
Sin selección, escribir un carácter de apertura del conjunto de pares del fichero SHALL insertar también el de cierre correspondiente y dejar el cursor entre ambos:
- En prosa (ficheros Markdown y ficheros sin lenguaje reconocido): `(`, `[`, `{` y `"`.
- En código (el resto de lenguajes, como JSON, Python, shell o env): `(`, `[`, `{`, `"` y `'`.

Esto aplica salvo que una asistencia específica del lenguaje lo sustituya.

#### Scenario: Paréntesis
- **WHEN** el usuario escribe `(` en una línea vacía de un `.txt`
- **THEN** la línea queda `()` con el cursor entre los dos caracteres

#### Scenario: Apóstrofo en Markdown
- **WHEN** el usuario escribe `don't` en un `.md`
- **THEN** la línea queda exactamente `don't`

#### Scenario: Comilla simple en código
- **WHEN** el usuario escribe `'` en una línea vacía de un `.py`
- **THEN** la línea queda `''` con el cursor entre las dos comillas

### Requirement: Envolver la selección
Con texto seleccionado en una sola línea, escribir un carácter de apertura de par SHALL envolver la selección con la pareja y mantener seleccionado el texto original, ahora entre los delimitadores.

#### Scenario: Envolver entre corchetes
- **WHEN** `abc` está seleccionado en un `.txt` y el usuario escribe `[`
- **THEN** el texto queda `[abc]` con `abc` seleccionado

### Requirement: Borrar un par vacío
`Backspace` con el cursor entre un par vacío (por ejemplo `(|)`) SHALL borrar ambos caracteres.

#### Scenario: Par vacío
- **WHEN** la línea es `()` con el cursor entre ambos y el usuario pulsa `Backspace`
- **THEN** la línea queda vacía

### Requirement: Continuación de listas Markdown
En Markdown, `Enter` sobre un elemento de lista no vacío SHALL insertar un nuevo elemento en la línea siguiente con el mismo sangrado. Las listas no ordenadas conservan el marcador (`-`, `*`, `+`); las ordenadas incrementan el número y conservan el separador (`.` o `)`).

#### Scenario: Lista no ordenada
- **WHEN** el cursor está al final de `  - uno` y el usuario pulsa `Enter`
- **THEN** la línea siguiente es `  - ` con el cursor al final

#### Scenario: Lista ordenada
- **WHEN** el cursor está al final de `3) tres` y el usuario pulsa `Enter`
- **THEN** la línea siguiente es `4) ` con el cursor al final

### Requirement: Salir de una lista Markdown
En Markdown, `Enter` sobre un elemento de lista vacío (solo marcador) SHALL borrar el marcador y dejar la línea vacía, sin insertar una línea nueva.

#### Scenario: Elemento vacío
- **WHEN** la línea es `- ` y el usuario pulsa `Enter`
- **THEN** la línea queda vacía con el cursor en la columna 0 y el número de líneas no cambia

### Requirement: Bloque de código Markdown
En Markdown, escribir el tercer acento grave en una línea que solo contiene dos y espacios SHALL completar un bloque cerrado: la línea de apertura, una línea vacía con el cursor y una línea de cierre, todas con el sangrado original.

#### Scenario: Expansión del bloque
- **WHEN** la línea contiene exactamente dos acentos graves, el cursor está al final y el usuario escribe un tercero
- **THEN** el documento contiene tres líneas: la de apertura con tres acentos graves, una vacía con el cursor y la de cierre con tres acentos graves

### Requirement: Bloques JSON
En JSON, sin selección, escribir `{` o `[` SHALL insertar el par en líneas separadas con una línea interior sangrada 4 espacios más que la actual, y SHALL colocar el cursor en esa línea.

#### Scenario: Objeto
- **WHEN** el usuario escribe `{` en una línea vacía de un `.json`
- **THEN** el documento contiene `{`, una línea interior de 4 espacios con el cursor al final y `}`

### Requirement: Claves JSON
En JSON, escribir una comilla donde puede empezar una clave (inicio de línea, o tras `{` o `,`) y sin `:` posterior en la línea SHALL insertar `"": ` con el cursor dentro de las comillas. Al escribir la comilla de cierre de una clave, SHALL saltarla y añadir `: ` si falta.

#### Scenario: Empezar una clave
- **WHEN** la línea es `    ` (sangrado) y el usuario escribe `"`
- **THEN** la línea queda `    "": ` con el cursor entre las comillas

#### Scenario: Cerrar una clave
- **WHEN** la línea es `"nombre"` con el cursor justo antes de la comilla final y el usuario escribe `"`
- **THEN** la línea queda `"nombre": ` con el cursor al final

### Requirement: Coma final en JSON
En JSON, `Enter` al final de una línea con contenido que no termina en `,`, `{`, `[`, `}` ni `]` SHALL añadir `,` antes del salto de línea y conservar el sangrado en la línea nueva.

#### Scenario: Tras un valor
- **WHEN** el cursor está al final de `  "a": 1` y el usuario pulsa `Enter`
- **THEN** la línea queda `  "a": 1,` y la siguiente empieza con 2 espacios

### Requirement: Envolver una clave JSON con comillas
En JSON, con una selección de una sola línea en posición de clave, escribir `"` SHALL envolverla con comillas, añadir `: ` detrás si falta y mantener la selección sobre el texto original.

#### Scenario: Convertir texto en clave
- **WHEN** `nombre` está seleccionado en la línea `nombre` y el usuario escribe `"`
- **THEN** la línea queda `"nombre": ` con `nombre` seleccionado

### Requirement: Asignación en ficheros env
En modo env, sobre una línea que solo contiene un nombre de clave válido (opcionalmente precedido de `export `) y con el cursor al final, `Espacio` SHALL insertar `=` en lugar del espacio, y `Enter` SHALL insertar `=` antes del salto de línea. Comentarios y líneas que ya contienen `=` MUST NOT verse afectados.

#### Scenario: Espacio tras la clave
- **WHEN** la línea es `API_KEY` con el cursor al final y el usuario pulsa `Espacio`
- **THEN** la línea queda `API_KEY=`

#### Scenario: Enter tras la clave
- **WHEN** la línea es `export DEBUG` con el cursor al final y el usuario pulsa `Enter`
- **THEN** la línea queda `export DEBUG=` y el cursor pasa a una línea nueva

#### Scenario: Comentario
- **WHEN** la línea es `# NOTA` y el usuario pulsa `Espacio`
- **THEN** se inserta un espacio normal

### Requirement: Saltar el carácter de cierre
Sin selección, escribir `)`, `]`, `}`, `"` o `'` cuando ese mismo carácter está justo a la derecha del cursor SHALL mover el cursor por encima de él en lugar de insertar otro.

#### Scenario: Cerrar un paréntesis auto-insertado
- **WHEN** el usuario escribe `(`, después `a` y después `)` en un `.txt`
- **THEN** la línea queda `(a)` con el cursor al final

#### Scenario: Cerrar una comilla a mano
- **WHEN** en un `.md` la línea es `"hola"` con el cursor antes de la comilla final y el usuario escribe `"`
- **THEN** la línea sigue siendo `"hola"` y el cursor queda al final

### Requirement: Comillas tras letra o número
Una comilla (`"` o `'`) escrita justo después de una letra o un número MUST NOT auto-cerrarse, en ningún tipo de fichero.

#### Scenario: Comilla tras una letra
- **WHEN** el usuario escribe `it's` en un `.py`
- **THEN** la línea queda exactamente `it's`
