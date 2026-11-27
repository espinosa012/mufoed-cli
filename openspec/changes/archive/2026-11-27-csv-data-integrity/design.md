# Design

## Context

Hoy hay tres representaciones del CSV que se sincronizan a mano en `src/vg_notebook/editors/csv_editor.py`:

1. `CsvEditor._data`: lista de filas con la cabecera en la posición 0.
2. `CsvDataFrame`: un `pandas.DataFrame` dentro de `CsvGrid`, con la cabecera como `columns`.
3. El texto de `CsvRawEditor`.

Las conversiones son ingenuas:

- `delimiter.join(row)` para escribir.
- `csv.reader` línea a línea para leer la vista de texto.
- `pd.DataFrame(rows[1:], columns=rows[0])` para la tabla.

Todos los fallos C1–C5 vienen de ahí. Además:

- `FileManager.read_text_file` lee con traducción universal de saltos de línea, así que el CRLF se pierde al leer.
- `FileManager.parse_csv` usa siempre el delimitador global.
- `VgNotebookApp._apply_csv_delimiter` asigna el nuevo delimitador a los editores abiertos sin volver a leer nada.

Al probar `csv.Sniffer` con las restricciones `,;|\t` sobre los casos de las specs:

- Acierta con `;`, `|`, tabulador, comillas, multilínea, solo cabecera y los ficheros de `sample-files/`.
- **Falla** (`csv.Error`) con una sola columna, con filas irregulares (`a,b` / `1,2,3`) y con el fichero vacío.

`sample-files/endpoints.csv` mezcla fines de línea CRLF y CR.

Motivación y alcance: `proposal.md`. Comportamiento exigido: `specs/csv-editing` y `specs/app-configuration`.

## Goals / Non-Goals

**Goals:**

- Un único modelo, puro Python y sin Textual, que sea la fuente de verdad de ambas vistas y que se pueda probar a fondo sin interfaz.
- Ida y vuelta exacta: `parse(serialize(rows)) == rows` para cualquier lista de filas de cadenas, y `save(open(file)) == file` byte a byte si no hay cambios.
- Que los tests y comportamientos de las specs base de `csv-editing` sigan valiendo.

**Non-Goals:**

- Rediseñar la interacción de la tabla, como la edición visible o el deshacer de Backspace (`csv-grid-ux`).
- Ficheros enormes: se sigue cargando todo en memoria y recargando la tabla completa.
- Conservar el formato original (comillas innecesarias, espacios) de las filas **no editadas** cuando sí hay ediciones en la tabla. Las celdas se conservan exactas, pero el texto de todo el fichero se vuelve a serializar.

## Decisions

### D1. `CsvDocument`: el texto como fuente de verdad

Nuevo módulo `src/vg_notebook/editors/csv_document.py`, sin dependencias de Textual:

```python
@dataclass
class CsvDocument:
    delimiter: str
    newline: str            # "\n" | "\r\n" | "\r"
    trailing_newline: bool
    text: str               # contenido actual (lo que se guarda)
    saved_text: str         # contenido en disco tras abrir/guardar

    rows -> list[list[str]]          # derivado de text (caché invalidada al cambiar text)
    set_text(text) -> None           # edición desde la vista de texto
    set_rows(rows) -> None           # edición desde la tabla
    set_cell(row, col, value)        # amplía la fila con "" si col >= len(row)
    insert_row(index) / delete_row(index)
    width -> int                     # longitud de la fila más larga
    is_dirty -> bool                 # text != saved_text
    mark_saved() -> None             # saved_text = text
```

- **Ediciones desde la tabla** (`set_rows`, `set_cell`, inserción y borrado): se reconstruye `text = serialize(rows)`, salvo que `rows == parse(saved_text)`; en ese caso `text = saved_text`. Así, editar y deshacer deja el fichero idéntico byte a byte (requisito "Guardar sin cambios conserva el fichero").
- **Ediciones desde la vista de texto**: `set_text` asigna el texto tal cual, aunque esté mal formado. La tabla muestra `rows`, la mejor interpretación posible con `csv.reader(strict=False)`. Alternar de vista sin editar en la tabla nunca reescribe `text` (requisito "Fidelidad de la vista de texto").
- Guardar siempre escribe `text`. `is_dirty` compara textos, que es la definición del requisito MODIFIED "Cambios sin guardar en CSV".
- **Alternativa descartada:** las filas como fuente de verdad. Obliga a reserializar al alternar desde la vista de texto, lo que destruye el texto mal formado y el formato que el usuario escribió.

### D2. Parseo y serialización con el módulo `csv`

- `parse(text, delimiter)` usa `csv.reader(io.StringIO(text, newline=""), delimiter=..., quotechar='"', doublequote=True, strict=False)`. Las líneas en blanco dan `[]` y se conservan como filas vacías.
- `serialize(rows, delimiter, newline, trailing_newline)` usa `csv.writer(..., quoting=csv.QUOTE_MINIMAL, lineterminator=newline)`. Si `trailing_newline` es falso, se recorta el último terminador.
- `csv.writer` entrecomilla los valores que contienen el delimitador, comillas, `\r` o `\n`. Las filas irregulares se escriben con su propia longitud.
- La ida y vuelta `parse(serialize(rows)) == rows` se verifica con **hypothesis**, que genera valores con delimitadores, comillas, `\r`, `\n` y unicode, y filas de longitudes distintas.
- Caso límite: con `trailing_newline=False`, una última fila `[]` o `[""]` no se distingue de "sin fila". Se normaliza al serializar (sin fila final vacía) y la propiedad se formula sobre `rows` sin filas vacías al final. Está documentado en el test.

### D3. Detección del delimitador en dos etapas

`detect_delimiter(text, default, *, suffix)`:

1. Si `suffix == ".tsv"`, devuelve `"\t"`.
2. `csv.Sniffer().sniff(sample, delimiters=",;|\t")`, con `sample` igual a los primeros 64 KiB. Solo se acepta si el delimitador detectado aparece en el primer registro, para evitar falsos positivos.
3. Si `Sniffer` falla o no se acepta: se cuentan las apariciones de cada candidato en el primer registro, fuera de comillas. Si hay un máximo único mayor que 0, se usa ese. Si hay empate y el valor por defecto está entre los empatados, se usa el valor por defecto; si no, el primero en el orden `,`, `;`, tabulador, `|`.
4. Si ningún candidato aparece, devuelve `default`. Cubre el fichero vacío y el de una sola columna.

La etapa 3 cubre las filas irregulares, donde `Sniffer` falla. El orden de preferencia es una convención y queda en los tests.

- **Alternativa descartada:** solo `Sniffer`. Falla justo en los casos que este change debe arreglar.

### D4. Fin de línea

`detect_newline(text)` cuenta `\r\n`, `\r` sueltos y `\n` sueltos fuera de comillas, y devuelve el más frecuente. En caso de empate, o si no hay ninguno, devuelve `"\n"`. `trailing_newline = text.endswith(("\n", "\r"))`.

Un fichero con fines de línea mezclados como `endpoints.csv` se guarda sin cambios byte a byte (D1). Si se edita, se guarda con el fin de línea mayoritario, lo que es una normalización aceptada.

- **Alternativa descartada:** conservar el terminador de cada fila. Es mucha complejidad para un caso raro.

### D5. E/S en `FileManager`

- `FileManager.read_csv(path, default_delimiter) -> CsvDocument` lee con `path.open(encoding="utf-8", newline="")` para no traducir los saltos de línea, y detecta el delimitador y el fin de línea.
- `FileManager.save_csv_editor` escribe `document.text` con `newline=""`.
- `read_text_file` y `write_text_file` no cambian para el resto de ficheros (fuera de alcance).
- `parse_csv` se elimina y sus tests pasan a probar `CsvDocument`.

### D6. Adaptación de los widgets

- **`CsvEditor`** recibe un `CsvDocument` (`CsvEditor(document=..., file_path=...)`). Para los tests existentes se conserva el atajo `CsvEditor(initial_data=rows, delimiter=",")`, que construye el documento serializando esas filas.
  - Se eliminan `_data`, `_initial_data`, `_sync_data_to_source` y `CsvDataFrame`.
  - `header`, `data` y `to_csv_text()` delegan en el documento.
  - El setter de `delimiter` se elimina: el delimitador es del documento y no cambia mientras el fichero está abierto. Se queda como propiedad de solo lectura.
- **`CsvGrid`** dibuja `document.rows`:
  - Tiene `document.width` columnas. La cabecera es la fila 0, rellenada con `""` hasta `width`.
  - Las filas de datos se muestran rellenadas con celdas vacías sin modificar el documento.
  - Las ediciones llaman a `document.set_cell`, `insert_row` o `delete_row`.
  - El historial de deshacer existente (tuplas fila, columna, valor) se mantiene, pero opera sobre el documento. Se elimina el centinela `-2` de inserción de filas a favor de entradas con tipo, para poder deshacer también la primera fila de un CSV con solo cabecera.
  - `Alt+Enter` con cero filas de datos inserta en la posición 1 (hoy la tabla sin filas ignora la tecla).
- **`CsvRawEditor`** se crea con `document.text` y llama a `document.set_text` en cada cambio. Al volver a la vista de texto se muestra `document.text`, que no se ha reserializado si no hubo ediciones en la tabla.
- La señal de "modificado" pasa a ser `document.is_dirty`. Se conserva el setter `CsvEditor.dirty = False`: el flujo de descartar al cerrar o salir (`app._handle_dirty_result`) lo usa antes de que el worker elimine la pestaña, y `action_quit` vuelve a consultar `dirty` inmediatamente. El setter activa un indicador de "descartado" que hace que `dirty` devuelva `False` hasta la siguiente edición. Sin él, la salida entraría en bucle preguntando por el mismo fichero. Lo cubre un test.

### D7. Configuración y ajustes

- `VgNotebookApp._apply_csv_delimiter` solo persiste el valor; deja de recorrer los editores abiertos.
- `SettingsModal` muestra `"\\t"` cuando el valor es un tabulador.
- El callback de `action_open_settings` traduce `\t` (dos caracteres, antes de `strip()`) a `"\t"`. El resto de la validación no cambia.
- `ConfigManager` ya acepta cualquier carácter único, incluido el tabulador.

### D8. Apertura de `.tsv`

`VgNotebookApp._create_editor_for_path` trata `.csv` y `.tsv` con el editor CSV. La detección recibe el sufijo (D3).

### D9. Dependencias

- Se elimina `pandas` de `[project].dependencies`.
- Se añade `hypothesis` al grupo `dev`.
- `uv lock` sin `--upgrade`.

## Risks / Trade-offs

- [Una ida y vuelta perfecta con `csv` tiene casos límite: filas vacías al final y `\r` dentro de campos sin comillas en la vista de texto] → Tests de propiedades con hypothesis sobre `serialize`/`parse` y casos explícitos para cada requisito de la spec. Los límites conocidos (D2) quedan documentados en los tests.
- [La heurística de detección puede elegir mal en ficheros ambiguos (`a,b;c`)] → Orden de preferencia determinista y valor por defecto en caso de empate. El usuario siempre ve el resultado en la tabla. Cambiar el delimitador de un fichero abierto queda como mejora futura (fuera de alcance).
- [Reconstruir la tabla desde `document.rows` en cada edición de cabecera o inserción ya era O(n) y sigue siéndolo] → Se acepta; el rendimiento es otro change.
- [Tests existentes acoplados a `CsvDataFrame`, `_data` y `delimiter.setter`] → Se reescriben contra la API pública del documento y del editor. Los de comportamiento (navegación, edición de celdas, deshacer) se conservan sin cambiar sus expectativas.
- [La reserialización tras editar en la tabla normaliza comillas y fines de línea mezclados] → Es aceptable y está documentado en Non-Goals y D4. Las celdas nunca cambian.

## Migration Plan

- No hay migración de datos: el formato en disco no cambia, solo deja de corromperse.
- Usuarios: el delimitador por defecto de `config.json` sigue funcionando, ahora como valor por defecto. Quien tenga un delimitador global distinto del de algunos ficheros verá esos ficheros correctamente sin tocar el ajuste.
- Rollback: revertir los commits del change.
