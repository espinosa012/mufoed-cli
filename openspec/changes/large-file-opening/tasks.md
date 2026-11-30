# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde antes de tocar nada (`uv run ruff check`, `uv run ruff format --check`, `uv run pyright` con 0 errores, `uv run pytest`), comprobando los códigos de salida. Guion medido: un PDF de 100 páginas bloquea 3,7 s y un `.md` de 5 MB, 2,8 s, sin aviso.

## 2. Ficheros grandes

- [x] 2.1 `FileManager.file_size`, `LARGE_FILE_BYTES`, `_opening`, `_open_now`, `_add_opened_tab` y la pregunta en `_open_file_in_tab` (D1, D2). Tests en `tests/test_large_files.py`, respondiendo con teclas o clics reales:
  - escenarios "Confirmar un fichero grande" (texto exacto de la pregunta), "Cancelar" (también con `Esc`), "Fichero pequeño" y "Pedirlo dos veces";
  - un CSV grande también pregunta;
  - restaurar la sesión y recargar tras un cambio en disco no preguntan;
  - `file_size` de una ruta inexistente devuelve `None`.

## 3. PDF en segundo plano

- [x] 3.1 `_open_pdf_in_background` y `_finish_pdf`, con el lector en un proceso aparte (`pdf_reader`, `extract_pdf_text_in_process`) (D3). Tests en `tests/test_large_files.py`, con `extract_pdf_text` bloqueada en un `threading.Event`:
  - escenario "La interfaz responde durante la extracción": aviso, texto escrito en otra pestaña antes de liberar y pestaña de solo lectura al final;
  - escenario "Pedirlo dos veces": una sola extracción y una pestaña;
  - un PDF cifrado muestra el diálogo y no abre pestaña;
  - un `OSError` avisa con `Cannot read`;
  - el proceso real: el mismo texto que en el propio proceso, errores, fallo del lector y la app abriendo un PDF real.

  Adaptar los tests de PDF de `test_main.py` y `test_modal_screens.py` para que esperen al worker.

## 4. Documentación

- [x] 4.1 README (ficheros grandes y PDF), AGENTS.md (File-type flows: despachador, `_opening`, worker `pdf`) y §4.9 del análisis (resuelto, con las mediciones). Verificar con `grep -n "4.9\|LARGE_FILE" notes/analisis-2026-11-27.md AGENTS.md`.

## 5. Verificación

- [x] 5.1 Puerta completa en verde comprobando códigos de salida, y `openspec validate large-file-opening --strict`.
- [x] 5.2 Recorrido guionizado con la app real, con los ficheros generados de la medición: el PDF de 100 páginas no bloquea (la app procesa teclas durante la extracción), y el `.md` de 5 MB pregunta y se abre al confirmar.
- [ ] 5.3 Clon limpio: `uv sync --locked`, puerta completa y `uv run pre-commit run --all-files`.

## Workflow follow-up

- Archivar el cambio con `/opsx:archive` cuando esté implementado y verificado.
