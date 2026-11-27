# Proposal

## Why

Hoy el editor CSV corrompe o pierde datos en casos habituales:

- Guardar un fichero con valores entrecomillados lo rompe (C1).
- Los campos multilínea se parten en varias filas (C2).
- Un CSV con solo cabecera pierde la cabecera y aparece como modificado nada más abrirlo (C3).
- Las filas irregulares tiran la app o se guardan como `"None"`/`"nan"` (C4).
- Cambiar el delimitador en ajustes reescribe en otro formato los ficheros abiertos al guardarlos (C5).
- Los ficheros con fin de línea CRLF se convierten a LF sin aviso.

Es la prioridad más alta de la hoja de ruta (`notes/analisis-2026-11-27.md` §2, §4.6 y §11, fase 1). Las specs base de `csv-editing` ya protegen el comportamiento que funciona, así que se puede rehacer el modelo con seguridad.

## What Changes

- **Lectura y escritura fieles**: todo el CSV se lee y escribe como dialecto CSV (RFC 4180):
  - Las comillas, los delimitadores dentro de valores y los saltos de línea dentro de campos se conservan.
  - Al guardar se entrecomilla lo que haga falta.
- **Guardar sin cambios no toca el fichero**: si los datos no difieren de los guardados, se escribe el texto original byte a byte.
- **Fin de línea y salto final**: se conserva el fin de línea del fichero (`\n`, `\r\n` o `\r`) y si termina o no en salto de línea.
- **Casos límite**:
  - Un CSV con solo cabecera muestra la cabecera y permite añadir la primera fila.
  - Un CSV vacío se abre sin errores.
  - Las filas con más o menos celdas que la cabecera se muestran completas y se guardan con su longitud original salvo que se editen.
- **Abrir no marca cambios**: abrir cualquier CSV válido deja la pestaña sin `*`.
- **BREAKING (comportamiento) — delimitador por fichero**:
  - Al abrir, el delimitador se detecta del contenido entre `,` `;` `|` y tabulador.
  - Si la detección no es concluyente, se usa el delimitador por defecto de `config.json`.
  - Los `.tsv` usan siempre tabulador.
  - Cada fichero se guarda con su propio delimitador. Cambiar el ajuste global ya no altera los ficheros abiertos; solo afecta a los que se abran después.
- **TSV**:
  - Los ficheros `.tsv` se abren en el editor CSV.
  - El diálogo de ajustes acepta `\t` para indicar tabulador y lo muestra así.
- **Vista de texto fiel**: alternar tabla ↔ texto sin editar en la tabla conserva exactamente el texto escrito en la vista de texto, aunque no sea CSV bien formado.
- **Sin pandas**: se elimina la dependencia; un único modelo de documento CSV es la fuente de verdad para ambas vistas.

### Fuera de alcance

- UX de la tabla:
  - Backspace sin deshacer (B11).
  - Bindings de la vista de texto (B12).
  - Edición visible de celdas y cabecera (B14, B18).
  - Barra de estado (B13).

  Todo esto va en el change `csv-grid-ux`.
- Rendimiento de recarga de la tabla con ficheros grandes (§6).
- Cambiar el delimitador de un fichero ya abierto desde la interfaz. Se podrá proponer como comando de la paleta más adelante.
- Encodings distintos de UTF-8 y la gestión del BOM.
- Fin de línea en ficheros que no son CSV.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `csv-editing`:
  - La apertura pasa a cubrir `.tsv` y a detectar el delimitador por fichero.
  - Se añaden requisitos de fidelidad de lectura y escritura, guardado sin cambios, fin de línea, CSV vacío o con solo cabecera, filas irregulares, delimitador propio de cada fichero, fidelidad de la vista de texto y "abrir no marca cambios".
- `app-configuration`:
  - El delimitador configurado pasa a ser el valor por defecto cuando la detección no es concluyente.
  - El diálogo de ajustes acepta `\t`.

## Impact

- **Código**:
  - `src/vg_notebook/editors/csv_editor.py`: nuevo modelo de documento; `CsvGrid`, `CsvRawEditor` y `CsvEditor` pasan a usarlo y desaparece `CsvDataFrame`.
  - `src/vg_notebook/managers/file_manager.py`: lectura y escritura CSV con `newline=""`, detección del delimitador.
  - `src/vg_notebook/app.py`: apertura de `.csv`/`.tsv` y ajuste del delimitador sin tocar los editores abiertos.
  - `src/vg_notebook/ui/modals/settings_modal.py`: `\t`.
- **Tests**:
  - Se reescriben los de `CsvDataFrame` y `parse_csv` contra el nuevo modelo.
  - Se añaden tests de ida y vuelta, incluidos tests basados en propiedades.
- **Dependencias**: se elimina `pandas` del runtime y se añade `hypothesis` al grupo `dev`.
- **Usuarios**: los ficheros abiertos conservan su delimitador; el ajuste global pasa a ser un valor por defecto.
