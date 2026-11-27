# Tasks

## 1. Línea base y dependencias

- [x] 1.1 Ejecutar `uv run pytest -q`, `uv run ruff check` y `uv run pyright` en `fix/csv-data-integrity` y anotar el resultado en "Línea base" al final de este fichero. Verificación: la sección existe y todo está en verde.
- [x] 1.2 Añadir `hypothesis` al grupo `dev` de `pyproject.toml` y ejecutar `uv lock` (sin `--upgrade`). Verificar que `uv run python -c "import hypothesis"` funciona. `pandas` se elimina en la tarea 4.4, cuando ya no se use.

## 2. Modelo `CsvDocument`

- [x] 2.1 Crear `src/vg_notebook/editors/csv_document.py` con `parse(text, delimiter)` y `serialize(rows, delimiter, newline, trailing_newline)` según D2. En `tests/test_csv_document.py`, añadir:
  - casos explícitos: comillas, delimitador dentro de un valor, `""`, campo multilínea, filas irregulares, líneas en blanco, texto vacío y comilla sin cerrar con `strict=False`;
  - una propiedad con hypothesis: `parse(serialize(rows)) == rows` para filas de longitudes variables con delimitadores, comillas, `\r`, `\n` y unicode, para cada delimitador candidato.

  Verificar con `uv run pytest tests/test_csv_document.py`.
- [x] 2.2 Implementar `detect_newline(text)` y la detección de salto final según D4. Tests con `\n`, `\r\n`, `\r`, mezcla mayoritaria, empate, sin salto final y saltos dentro de comillas (que no cuentan). Verificar con `uv run pytest tests/test_csv_document.py`.
- [x] 2.3 Implementar `detect_delimiter(text, default, *, suffix)` según D3. Tests con:
  - todos los escenarios de "Detección del delimitador";
  - `sample-files/endpoints.csv` y `sample-files/test.csv`, que deben dar `;`;
  - filas irregulares, que deben resolverse por conteo en la cabecera;
  - una sola columna y fichero vacío, que deben usar el valor por defecto;
  - empate con el valor por defecto entre los empatados, y empate sin él;
  - `.tsv`, que debe dar tabulador siempre.

  Verificar con `uv run pytest tests/test_csv_document.py`.
- [x] 2.4 Implementar la clase `CsvDocument` según D1:
  - `from_text(text, *, default_delimiter, suffix)`;
  - `text`, `saved_text`, `rows`, `width`;
  - `set_text`, `set_rows`, `set_cell` (amplía la fila), `insert_row`, `delete_row`;
  - `is_dirty` y `mark_saved`.

  Tests:
  - abrir y guardar sin cambios da `text == saved_text` byte a byte (comillas innecesarias, CRLF, sin salto final, mezcla de fines de línea);
  - editar y restaurar el valor original devuelve `text == saved_text`;
  - `set_text` con texto mal formado se conserva tal cual;
  - una edición de celda en un fichero con una fila corta conserva la longitud de las demás filas;
  - `set_cell` fuera de la longitud de la fila la amplía con `""`.

  Verificar con `uv run pytest tests/test_csv_document.py` y `uv run pyright`.

## 3. Lectura y escritura en `FileManager`

- [x] 3.1 Añadir `FileManager.read_csv(path, default_delimiter) -> CsvDocument`, que lee con `newline=""` (D5). Cambiar `save_csv_editor` para que escriba `document.text` con `newline=""` y llame a `mark_saved`. Eliminar `parse_csv` y migrar sus tests de `tests/test_main.py` a `read_csv`. Verificar con tests en `tmp_path` que leer y guardar `sample-files/endpoints.csv` (copiado) sin cambios deja el fichero idéntico byte a byte (`filecmp.cmp(..., shallow=False)`).

## 4. Widgets del editor CSV

- [x] 4.1 Hacer que `CsvEditor` reciba `document` (y conserve el atajo `initial_data=` + `delimiter=`) y delegue en él `header`, `data`, `to_csv_text`, `delimiter` (solo lectura) y `dirty`, con el setter de "descartado" de D6. Eliminar `_data`, `_initial_data` y `_sync_data_to_source`. Verificar que los tests de `TestCsvEditorToggle` y `TestCsvEditorNavigation` siguen pasando y añadir un test del setter `dirty = False`.
- [x] 4.2 Hacer que `CsvGrid` dibuje desde `document.rows` con `document.width` columnas (cabecera y filas rellenadas solo para mostrar) y que edite mediante `set_cell`, `insert_row` y `delete_row`. Sustituir el centinela `-2` del historial por entradas con tipo. `Alt+Enter` con cero filas inserta la primera fila. Verificar que los tests de edición, deshacer, rehacer, cabecera y portapapeles de `tests/test_csv_editor.py` pasan sin cambiar sus expectativas, y añadir tests para:
  - "Filas irregulares" (los tres escenarios);
  - "CSV con solo cabecera" (los dos escenarios).
- [x] 4.3 Hacer que `CsvRawEditor` se cree con `document.text` y llame a `document.set_text` en cada cambio. Alternar sin editar en la tabla muestra el mismo texto. Añadir tests para:
  - "Fidelidad de la vista de texto" (comilla sin cerrar);
  - "CSV vacío" (rellenar desde la vista de texto);
  - el escenario "Cambio de formato en la vista de texto" de "Cambios sin guardar en CSV".
- [x] 4.4 Eliminar `CsvDataFrame` y el import de `pandas`, sacar `pandas` de `[project].dependencies` y ejecutar `uv lock`. Reescribir los tests `test_data_frame_*` contra `CsvDocument` o eliminarlos si ya están cubiertos en `test_csv_document.py`, dejando constancia en el commit. Verificar que `grep -rn pandas src tests pyproject.toml` no devuelve nada y que `uv run pytest -q` pasa.

## 5. Integración en la app

- [x] 5.1 En `VgNotebookApp._create_editor_for_path`, abrir `.csv` y `.tsv` con `FileManager.read_csv(path, config.csv_delimiter)` (D8). Tests de app (`run_test`) para:
  - "Abrir un CSV" y "Abrir un TSV";
  - "Punto y coma con valor por defecto coma";
  - "Abrir no marca cambios": abrir un CSV con filas irregulares, comillas y CRLF, pulsar `Ctrl+,` dos veces y comprobar que la etiqueta no tiene `*`.
- [x] 5.2 Hacer que `_apply_csv_delimiter` solo persista el valor (D7). Test del escenario "Cambiar el ajuste con un fichero abierto": el fichero abierto con `;` se guarda con `;` tras cambiar el valor por defecto a `,`.
- [x] 5.3 Guardado de extremo a extremo desde la app. Tests para:
  - "Delimitador dentro de un valor";
  - "Comillas dentro de un valor";
  - "Campo multilínea";
  - "Guardar sin editar" y "Editar y deshacer", ambos byte a byte;
  - "Fichero CRLF editado" y "Sin salto final".

## 6. Ajustes: tabulador

- [x] 6.1 Hacer que `SettingsModal` muestre `\t` cuando el delimitador es un tabulador y que el callback de `action_open_settings` traduzca `\t` a tabulador antes de `strip()` (D7). Tests para el escenario "Tabulador" (incluido reabrir el diálogo) y para que el escenario "Delimitador demasiado largo" siga igual.

## 7. Documentación

- [x] 7.1 Actualizar el README (tipos de fichero: `.tsv`, detección del delimitador, valor por defecto en Configuración) y `AGENTS.md` (`CsvDocument` como fuente de verdad, `read_csv`, sin pandas). Marcar en `notes/analisis-2026-11-27.md` los hallazgos C1–C5 y B15 como resueltos por `csv-data-integrity`. Verificar con revisión con `grep` de que no quedan menciones a `CsvDataFrame`, `parse_csv` ni pandas.

## 8. Verificación final

- [x] 8.1 En un clon limpio de la rama, ejecutar `uv sync --locked && uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest -q` y `uv run pre-commit run --all-files`. Todo debe pasar.
- [x] 8.2 Recorrido guionizado contra la app real (harness `run_test()`) de todos los escenarios de `specs/csv-editing` (base y delta) y de `specs/app-configuration`, usando copias de `sample-files/*.csv` en un directorio temporal. Anotar el resultado al final de este fichero.
- [x] 8.3 Ejecutar `openspec validate csv-data-integrity --strict` y `openspec validate --specs --strict`. Ambos deben pasar.

## Workflow follow-up

- Commits por bloque en `fix/csv-data-integrity`; el merge a `main` queda a decisión del usuario.
- Archivar con `/opsx:archive` tras la verificación final.
- Siguiente change de la hoja de ruta: `safe-file-operations`.

## Línea base

- 2026-11-27, rama `fix/csv-data-integrity` (58452df): `uv run pytest -q` da **269 passed**; `ruff check` sin avisos; `pyright` con 0 errores y 41 warnings (los de los tests).

## Notas de implementación

- **D2**: se usa `csv.writer` tal como estaba previsto. En Python 3.11 entrecomilla los valores con `\r` o `\n` aunque no coincidan con el terminador, cosa que se comprobó antes de implementar. La ida y vuelta se verifica con dos propiedades de hypothesis (300 ejemplos cada una, con y sin salto final), para los cuatro delimitadores y los tres fines de línea.
- **D3**: comprobado empíricamente que `csv.Sniffer` falla con filas irregulares, una sola columna y fichero vacío; esos casos los resuelve el conteo en la cabecera o el valor por defecto.
- **Vista de texto**: `TextArea` normaliza los fines de línea mezclados al cargar sin emitir `Changed`. `CsvEditor` guarda el texto tal como lo cargó la vista y, si no hay edición real, conserva el texto original del documento. Lo cubre `test_untouched_raw_view_keeps_mixed_newlines`, y en el recorrido 8.2, `endpoints.csv` (CRLF y CR mezclados) queda idéntico byte a byte tras alternar y guardar.
- **Tests cuyas expectativas cambian**, ambos por diseño:
  - `test_ctrl_a_select_all` y `test_save_csv_editor`: la vista de texto y el guardado usan ahora el CSV serializado, que termina en salto de línea, en lugar de `"\n".join`.
  - `test_csv_editor_delimiter_setter` pasa a `test_csv_editor_delimiter_is_read_only` (D6).
  - Los tests de `CsvDataFrame` y `parse_csv` se reescribieron contra `CsvDocument` y `read_csv`.
- **8.1**: en un clon limpio pasan ruff, el formato, pyright (0 errores), pytest (350) y los 9 hooks de pre-commit.
- **8.2**: recorrido guionizado con copias de `sample-files/`: **29/29 OK**, sin discrepancias con las specs. Cubre:
  - `endpoints.csv` y `test.csv`: detección de `;`, abrir sin cambios, alternar y guardar idéntico;
  - los escenarios base de `csv-editing`: colores, editar, cancelar, deshacer y rehacer, insertar fila, anchos persistidos y restaurados, y borrado de palabra en la vista de texto;
  - `app-configuration`: ajustes con `;;`, `|`, `\t` y Esc; valor por defecto en un fichero de una columna; un fichero abierto conserva su delimitador; configuración corrupta.

  Los escenarios delta están cubiertos uno a uno en `tests/test_csv_integrity.py` (25 tests).
