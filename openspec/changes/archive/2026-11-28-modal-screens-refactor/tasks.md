# Tasks

## 1. Línea base

- [x] 1.1 Ejecutar `uv run pytest -q`, `uv run ruff check` y `uv run pyright` en `refactor/modal-screens` y anotar el resultado en "Línea base" al final de este fichero.

## 2. Modales con `dismiss`

- [x] 2.1 Convertir `SaveDiscardCancelModal`, `ConfirmModal`, `DeleteConfirmModal` e `InfoModal` en `ModalScreen[T]` con `dismiss` y sin callbacks (D1). Añadir a `tests/conftest.py` un helper `answer(app, value)` (o `pilot.click`) y migrar los tests de esos modales en `tests/test_main.py` y `tests/test_safe_file_operations.py`. Verificar que sus expectativas no cambian.
- [x] 2.2 Hacer que `SettingsModal` valide dentro del diálogo (`parse_delimiter`, aviso sin cerrar) y devuelva `str | None`. La app la abre con `push_screen(..., callback)`. Migrar los tests de ajustes de `test_main.py`, `test_isolation.py` y `test_csv_integrity.py` (escenarios "Guardar un delimitador válido", "Delimitador demasiado largo" y "Tabulador").

## 3. Petición de nombre y autocompletado

- [x] 3.1 Convertir `FilenamePromptModal` en `ModalScreen[str | None]` con `initial` y `root` (D1 y D4). Reescribir `PathSuggester` y `PathCompleterInput` según D4: síncronos, relativos a la raíz y con reinicio al escribir. Tests unitarios de `completions` (relativo, absoluto, `~`, prefijo vacío, sin coincidencias, que solo devuelve directorios) y tests del widget para los escenarios de "Autocompletado de rutas al guardar".

## 4. Flujos secuenciales

- [x] 4.1 Implementar `_save_as_flow`, `_resolve_unsaved`, `_close_flow` y `_quit_flow` como workers (D2), y eliminar `_prompt_filename_and_save`, `_show_dirty_modal`, `_handle_dirty_result` y `_handle_dirty_save`. Migrar `_save_untitled_as` y los demás tests que usan la petición de nombre, y verificar que pasan sin cambiar expectativas: cerrar y salir con cambios, sobrescritura, `TestOrdenDeLosDialogos` y `TestSalirConVariosFicheros`. Añadir el test de regresión de B10 (Ctrl+W → Esc → Ctrl+W vuelve a preguntar).
- [x] 4.2 Implementar `check_action` (D3). Tests de "Petición de nombre modal": con la petición abierta, `Ctrl+N` no crea pestaña; `Ctrl+S` dos veces deja una sola petición; con cualquier modal abierto, `Ctrl+W` no cierra pestañas.

## 5. Guardar como y B20

- [x] 5.1 Añadir el binding `ctrl+shift+s`, `action_save_as` y `SaveAsCommandProvider` (D5). Tests de app para los escenarios de "Guardar como" y "Reglas de destino al guardar como": copia con otro nombre, petición rellenada, reabrir el original, mismo nombre, destino existente con "No" y solo lectura. Test de que el comando "save as" aparece en la paleta y lanza el flujo.
- [x] 5.2 Mostrar `*` en las pestañas sin título (D6). Test del escenario "Pestaña sin título". Actualizar las expectativas de etiquetas `untitled-N` con contenido en los tests existentes, dejando constancia en las notas.

## 6. Documentación

- [x] 6.1 README: añadir "save as" a los atajos (`Ctrl+Shift+S`, que solo funciona en terminales con el protocolo de kitty, y siempre desde la paleta), contar que los atajos se bloquean con un diálogo abierto y que el autocompletado es relativo a la raíz. `AGENTS.md`: patrón `ModalScreen[T]` + `dismiss` + flujos como workers, `check_action` y el helper de tests. Marcar B4, B5, B10 y B20 como resueltos en `notes/analisis-2026-11-27.md`.

## 7. Verificación final

- [x] 7.1 En un clon limpio, `uv sync --locked`, ruff (check y format), pyright con 0 errores, `pytest -q` y `pre-commit run --all-files`, todo en verde.
- [x] 7.2 Repetir los recorridos guionizados de `bootstrap-tooling`, `csv-data-integrity` y `safe-file-operations`, adaptando solo la forma de responder a los diálogos y las etiquetas `untitled-N*`. Añadir los escenarios de esta delta.
- [x] 7.3 Comprobación manual de `Ctrl+Shift+S` en el terminal del usuario, si lo soporta, y de "save as" desde la paleta.
- [x] 7.4 Ejecutar `openspec validate modal-screens-refactor --strict` y `openspec validate --specs --strict`.

## Workflow follow-up

- Commits por bloque en `refactor/modal-screens`.
- Archivar con `/opsx:archive`, que sincroniza la delta de `tab-management`.
- Siguientes changes: `language-registry` y `editor-keyboard-ux`.

## Línea base

- 2026-11-28, rama `refactor/modal-screens` (1dab3b7): pytest `410 passed in 44.03s`; ruff sin avisos; pyright `0 errors, 48 warnings, 0 informations`.

## Notas de implementación

- **2.1**: los tests unitarios de `SaveDiscardCancelModal` y `DeleteConfirmModal` pasan a abrir el modal en una `App` mínima con el helper `modal_result` de `conftest.py` y comprueban el valor de `dismiss`. Se fusiona `test_title_includes_filename` con `test_stores_path`, que ya lo cubría.
- **3.1, bug encontrado al probar Guardar como**: `PathInput` declaraba sus atributos después de `Input.__init__`, y un valor inicial no vacío dispara el *watcher* durante ese constructor. Se declaran antes; lo cubren los tests de Guardar como (petición rellenada).
- **5.2 (B20)**: 3 expectativas de `tests/test_safe_file_operations.py` pasan de `untitled-1` a `untitled-1*` (pestañas sin título con contenido), como pide la delta.
- **Proceso**: un commit intermedio entró con 2 errores de pyright en un test, porque `| tail -1` ocultaba el código de salida. Se corrigió con `--amend`, y la comprobación de pyright pasó a exigir explícitamente "0 errors".
- **7.1**: en un clon limpio pasan ruff, el formato, pyright (0 errores), pytest (**431**, frente a 410 de la línea base) y los 9 hooks de pre-commit.
- **7.2**: los recorridos de los changes anteriores dan lo mismo que entonces: `bootstrap-tooling` 24/24, `csv-data-integrity` 29/29 y `safe-file-operations` 21/21. En los dos últimos solo cambió la forma de responder a los diálogos (escribir en el campo y pulsar Enter, en lugar de llamar a `_callback`) y dos etiquetas `untitled-N` que ahora son `untitled-N*`. El recorrido nuevo de esta delta, con pulsaciones reales y la app lanzada desde otro directorio, da **12/12**. Cubre:
  - el `*` en las pestañas sin título;
  - la petición modal con los atajos bloqueados;
  - `Tab` relativo a la raíz;
  - "save as" desde la paleta, con la petición rellenada, la copia y el original intacto;
  - `Ctrl+Shift+S` (con la codificación de kitty en el harness);
  - el destino abierto en otra pestaña;
  - B10;
  - salir.
- **7.4**: `openspec validate modal-screens-refactor --strict` y `openspec validate --specs --strict` pasan.
- **7.3**: comprobación manual del usuario el 2026-11-28 en su terminal. Tanto "save as" desde la paleta (`Ctrl+P`) como `Ctrl+Shift+S` abren la petición de nombre, así que su terminal distingue `Ctrl+Shift+S` de `Ctrl+S`. En la carpeta de prueba no quedó ninguna copia guardada (la prueba se cerró sin guardar); el guardado con otro nombre lo cubren `TestGuardarComo` y el recorrido 7.2.
