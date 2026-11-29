# Spec Delta

## MODIFIED Requirements

### Requirement: Anchos de columna
`Ctrl+Shift+→` y `Ctrl+Shift+←` SHALL ensanchar y estrechar la columna actual en 2 caracteres, entre 3 y 80. Arrastrar el borde de una columna con el ratón SHALL cambiar su ancho (mínimo 3). Cambiar un ancho SHALL conservar la celda del cursor y el desplazamiento de la tabla. Los anchos SHALL guardarse por fichero y restaurarse al reabrirlo.

#### Scenario: Ensanchar y reabrir
- **WHEN** el usuario ensancha la primera columna de `datos.csv` de 16 a 18, la cierra y la vuelve a abrir
- **THEN** la primera columna mide 18

#### Scenario: Ensanchar sin perder la posición
- **WHEN** el cursor está en la fila 41, columna 2, de un CSV de 100 filas y el usuario pulsa `Ctrl+Shift+→`
- **THEN** la columna 2 es 2 caracteres más ancha, el cursor sigue en la fila 41, columna 2, y la tabla no vuelve arriba

### Requirement: Vista de texto
La vista de texto SHALL mostrar el CSV como texto editable con números de línea, con el teclado descrito en "Teclado de la vista de texto".

#### Scenario: Borrar palabra en la vista de texto
- **WHEN** el cursor está al final de `uno,dos` en la vista de texto y el usuario pulsa `Alt+Backspace`
- **THEN** se borra la última palabra de la línea

## ADDED Requirements

### Requirement: Celda en edición visible
Mientras se edita una celda de la tabla, la celda SHALL mostrar el texto escrito seguido de un cursor `▏`, con un estilo propio. Al confirmar o cancelar SHALL volver a mostrarse como las demás.

#### Scenario: Editar con F2
- **WHEN** el usuario pulsa `F2` sobre una celda con `bb` y escribe `X`
- **THEN** la celda muestra `bbX▏` con el estilo de edición, y tras `Enter` muestra `bbX` sin cursor ni estilo de edición

### Requirement: Vaciar una celda
Sin una edición en curso, `Backspace` y `Supr` en la tabla SHALL vaciar la celda actual, y `Ctrl+Z` SHALL recuperar su valor.

#### Scenario: Backspace sin editar
- **WHEN** el cursor está en una celda con `aa`, sin edición en curso, y el usuario pulsa `Backspace`
- **THEN** la celda queda vacía, y `Ctrl+Z` la devuelve a `aa`

### Requirement: Edición de la cabecera
`Home` y `Ctrl+↑` en la tabla SHALL seleccionar la celda de cabecera de la columna actual: se resalta y el cursor de datos se oculta. Con la cabecera seleccionada:
- `←` / `→` SHALL cambiar de columna.
- Escribir o `F2` SHALL editarla como una celda.
- `Enter` SHALL confirmar y bajar a la fila 1.
- `Tab` / `Shift+Tab` SHALL confirmar y cambiar de columna.
- `Esc` SHALL cancelar la edición; sin edición, SHALL volver a la fila 1, igual que `↓`.

`Ctrl+Z` SHALL deshacer los cambios de cabecera.

#### Scenario: Renombrar una columna
- **WHEN** el cursor está en la fila 1, columna 1, de un CSV con cabecera `h1,h2` y fila `aa,bb`, y el usuario pulsa `Home`, escribe `id` y pulsa `Enter`
- **THEN** la cabecera es `id,h2`, la fila 1 sigue siendo `aa,bb` y el cursor está en la fila 1, columna 1

#### Scenario: Cambiar de columna en la cabecera
- **WHEN** con la cabecera de la columna 1 seleccionada el usuario pulsa `→` y `F2`, escribe `x` y pulsa `Enter`
- **THEN** la cabecera es `h1,h2x`

#### Scenario: Volver a los datos sin cambios
- **WHEN** con la cabecera seleccionada el usuario pulsa `Esc`
- **THEN** la cabecera no cambia, deja de estar resaltada y el cursor de datos vuelve a la fila 1 de esa columna

#### Scenario: Deshacer un cambio de cabecera
- **WHEN** el usuario renombra `h1` a `id` y pulsa `Ctrl+Z`
- **THEN** la cabecera vuelve a ser `h1,h2`

### Requirement: Teclado de la vista de texto
La vista de texto del CSV SHALL responder al teclado igual que el editor de texto (Escape, selección por páginas, palabras con `Ctrl` y `Alt`, `Ctrl+D`, portapapeles del sistema, `Ctrl+A/Z/Y`, `Ctrl+W`), sin asistentes de lenguaje ni auto-pares. `Tab` SHALL insertar un carácter de tabulación y MUST NOT mover el foco.

#### Scenario: Seleccionar por palabras
- **WHEN** el cursor está al principio de `uno,dos` en la vista de texto y el usuario pulsa `Alt+Shift+→`
- **THEN** queda seleccionada la palabra `uno`

#### Scenario: Tab en la vista de texto
- **WHEN** el usuario pulsa `Tab` al principio de una línea de la vista de texto
- **THEN** la línea empieza por un carácter de tabulación y el foco sigue en la vista de texto

#### Scenario: Duplicar línea
- **WHEN** el cursor está en la línea `aa,bb` sin selección y el usuario pulsa `Ctrl+D`
- **THEN** la línea `aa,bb` aparece dos veces seguidas

#### Scenario: Escape en la vista de texto
- **WHEN** hay texto seleccionado en la vista de texto y el usuario pulsa `Escape`
- **THEN** no queda nada seleccionado y el foco sigue en la vista de texto
