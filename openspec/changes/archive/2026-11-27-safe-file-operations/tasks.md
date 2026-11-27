# Tasks

## 1. Línea base y dependencia

- [x] 1.1 Ejecutar `uv run pytest -q`, `uv run ruff check` y `uv run pyright` en `fix/safe-file-operations` y anotar el resultado en "Línea base" al final de este fichero. Verificación: la sección existe y todo está en verde.
- [x] 1.2 Añadir `send2trash>=1.8` a `[project].dependencies` y ejecutar `uv lock` (sin `--upgrade`). Verificar que `uv run python -c "import send2trash"` funciona.

## 2. Escritura atómica

- [x] 2.1 Crear `src/vg_notebook/managers/atomic_write.py` con `atomic_write_text` según D1. En `tests/test_atomic_write.py`:
  - contenido escrito y sin temporales sobrantes en el directorio;
  - un fallo simulado durante la escritura y otro en `os.replace` dejan el fichero original intacto y no dejan temporales;
  - se conservan los permisos de un fichero `0o755`;
  - un fichero nuevo recibe `0o666 & ~umask`;
  - escribir a través de un enlace simbólico actualiza el destino y deja el enlace como enlace;
  - `newline=""` conserva `\r\n`;
  - la alternativa directa cuando `mkstemp` lanza `PermissionError`.

  Verificar con `uv run pytest tests/test_atomic_write.py`.
- [x] 2.2 Usar `atomic_write_text` en `FileManager.write_text_file`, `FileManager.save_csv_editor` (`newline=""`) y `ConfigManager._save_config`. Verificar que la suite sigue en verde, incluido el test byte a byte de `endpoints.csv`, y añadir:
  - un test de app para "Fallo durante la escritura": se simula el fallo, el fichero conserva su contenido, se muestra "Save failed" y la pestaña sigue con `*`;
  - un test de `ConfigManager` para "Fallo al guardar un ajuste": `config.json` intacto y sin excepción.

## 3. Registro de ficheros abiertos

- [x] 3.1 En `TabManager.add_tab`, registrar la ruta antes de lanzar el worker (D4). Test "Aperturas rápidas": dos llamadas seguidas a `_open_file_in_tab` sin `pause` entre ellas dan una sola pestaña.
- [x] 3.2 Añadir a `TabManager` los métodos `register_saved_path`, `open_paths_under`, `editor_for_path` y `close_tabs_under`. Eliminar `remove_file_from_tracking` y `close_tab_by_file_path`. Llamar a `register_saved_path` desde `_save_content` cuando cambia la ruta del editor. Tests unitarios de `open_paths_under`: fichero, directorio, subdirectorio, rutas con prefijo común que no son descendientes (`docs` frente a `docs2`) y enlace simbólico (D3). Test de app para "Reabrir tras guardar con nombre".

## 4. "Guardar como"

- [x] 4.1 Crear `ui/modals/confirm_modal.py` (`ConfirmModal`: mensaje, Yes/No y Esc = No) siguiendo el patrón de `DeleteConfirmModal`, y exportarlo en `ui/modals/__init__.py`. Tests del modal: Yes, No y Esc.
- [x] 4.2 Añadir al callback de `_prompt_filename_and_save` las comprobaciones de D5. Tests de app para "Confirmar la sobrescritura", "Rechazar la sobrescritura" (incluido que en el flujo de cerrar con cambios la pestaña no se cierra) y "Destino abierto en otra pestaña". Verificar que los tests existentes de guardar sin título siguen pasando.

## 5. Borrado

- [x] 5.1 Añadir `FileManager.trash` y `FileManager.delete_permanently` según D2. Tests:
  - `trash` delega en `send2trash.send2trash` (sustituido en el test);
  - `delete_permanently` sobre un fichero, un directorio, un enlace a un directorio (el destino queda intacto) y un enlace roto.
- [x] 5.2 Hacer que `DeleteConfirmModal` acepte `dirty_names` y muestre "Unsaved changes in: …". Test del modal con y sin nombres.
- [x] 5.3 Reescribir `action_prompt_delete_path`, `_delete_path` y `_finish_delete` según D3, incluida la comprobación `exists() or is_symlink()`. Tests de app, con `FileManager.trash` sustituido, para:
  - "Confirmar el borrado" y "Borrar un directorio";
  - "Volumen sin papelera" y "Rechazar el borrado definitivo";
  - "Enlace a un directorio";
  - "Borrar un fichero abierto" y "Borrar un directorio con ficheros abiertos";
  - "Recrear un fichero borrado";
  - "Fichero con cambios", donde el diálogo nombra el fichero y la pestaña se cierra sin pasar por `SaveDiscardCancelModal`.

  Verificar que "Cancelar el borrado" e "Intentar borrar la raíz" siguen cubiertos.

- [x] 5.4 (Añadida durante 7.2, decidida por el usuario.) Arreglar B3: el flujo de cerrar o salir con cambios (`_handle_dirty_result` y `_handle_dirty_save`) debe cerrar la pestaña del editor preguntado, no la activa. Usar un `TabManager.remove_tab_for_editor(editor)` nuevo. Tests de regresión con 3 ficheros y el último activo: "No" en cada pregunta pregunta por los tres y sale; "Yes" en cada pregunta guarda los tres (escenario "Varios ficheros modificados"). Verificar con `uv run pytest -q`.

## 6. Documentación

- [x] 6.1 Actualizar el README (borrado a la papelera con alternativa de borrado definitivo; confirmación al sobrescribir) y `AGENTS.md` (`atomic_write_text` como único punto de escritura; `TabManager` como registro síncrono; `close_tabs_under`; los tests deben sustituir `FileManager.trash`). Marcar C6, C7, C8, B1 y B2 como resueltos en `notes/analisis-2026-11-27.md`. Verificar con `grep` que no quedan referencias a `remove_file_from_tracking`, `close_tab_by_file_path` ni a `shutil.rmtree` fuera de `delete_permanently`.

## 7. Verificación final

- [x] 7.1 En un clon limpio de la rama, ejecutar `uv sync --locked && uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest -q` y `uv run pre-commit run --all-files`. Todo debe pasar.
- [x] 7.2 Recorrido guionizado contra la app real (harness `run_test()`) de todos los escenarios de las specs delta y de los escenarios base de `file-explorer` y `tab-management`, en un directorio temporal y con `FileManager.trash` sustituido.
- [x] 7.3 Comprobación manual de la papelera real: lanzar la app sobre un directorio temporal con un fichero desechable, borrarlo con `Delete` → "Yes" y comprobar que aparece en la papelera del sistema. Anotar el resultado.
- [x] 7.4 Ejecutar `openspec validate safe-file-operations --strict` y `openspec validate --specs --strict`. Ambos deben pasar.

## Workflow follow-up

- Commits por bloque en `fix/safe-file-operations`; el merge a `main` queda a decisión del usuario.
- Archivar con `/opsx:archive` tras la verificación final.
- Siguiente en la hoja de ruta (fase 2): `document-model-and-messages`.

## Línea base

- 2026-11-27, rama `fix/safe-file-operations` (8bb3719): `uv run pytest -q` da **350 passed**; `ruff check` sin avisos; `pyright` con 0 errores y 42 warnings (los de los tests).

## Notas de implementación

- **4.2: bug previo encontrado (B19).** `SaveDiscardCancelModal` y `DeleteConfirmModal` ejecutaban el callback antes de `pop_screen()`. En el flujo de cerrar con cambios, la petición de nombre se montaba sobre el diálogo y se destruía con él, y salir con varios ficheros modificados cerraba el segundo diálogo al instante. Como el escenario "Rechazar la sobrescritura" en el flujo de cerrar lo requería, se invirtió el orden (cerrar y después invocar) en ambos diálogos y en el nuevo `ConfirmModal`. Tests de regresión en `TestOrdenDeLosDialogos`; con el orden antiguo fallan 3 tests.
- **3.1**: al registrar antes de montar, una segunda apertura llega a `focus_open_file` cuando el pane aún no existe. En ese caso se devuelve sin hacer nada, porque el worker de la primera apertura muestra y enfoca la pestaña.
- **5.3**: para poder probarlo, `action_prompt_delete_path` se separó en la lectura del cursor del explorador y `prompt_delete(path)`. Los tests llaman a `prompt_delete`, y un test aparte pulsa `Delete` sobre un nodo real del árbol. Las pestañas afectadas se calculan **antes** de borrar, porque después un enlace simbólico ya no se distingue de un fichero.
- **Red de seguridad**: en `tests/conftest.py`, una fixture `autouse` sustituye `send2trash.send2trash` por una función que falla, de modo que ningún test puede mover ficheros a la papelera real del usuario.
- **7.1**: en un clon limpio pasan ruff, el formato, pyright (0 errores), pytest y los 9 hooks de pre-commit.
- **7.2: el recorrido guionizado destapó dos fallos que los tests no cubrían.**
  1. **Cierre concurrente de pestañas**: borrar un directorio con varias pestañas abiertas, siendo la activa una de ellas, lanzaba un worker por pane, y Textual fallaba con `ValueError: No Tab with id …`, lo que cerraba la app. Ahora `close_tabs` elimina los panes de uno en uno en un único worker. Test de regresión: `test_delete_directory_with_active_tab_inside`.
  2. **B3 (previo, con pérdida de datos)**: al salir con varios ficheros modificados, cada respuesta cerraba la pestaña *activa* en lugar de la del fichero preguntado, de modo que un fichero nunca se preguntaba y sus cambios se perdían. Incumplía la spec base "Salir con cambios sin guardar". Con el visto bueno del usuario se arregló aquí (tarea 5.4, requisito MODIFIED con el escenario "Varios ficheros modificados"). Tests de regresión en `TestSalirConVariosFicheros`; con el código anterior fallan los dos.

  Resultado final: **21/21**. Cubre:
  - guardar como, sobrescribir (sí, no y Esc) y destino abierto en otra pestaña;
  - doble apertura rápida;
  - fallo de escritura atómica;
  - borrar un fichero modificado, un directorio, sin papelera (sí y no), un enlace simbólico y la raíz;
  - recrear un fichero borrado;
  - permisos;
  - salir con 3 ficheros modificados;
  - que no queden temporales.
- **7.3**: comprobación manual del usuario el 2026-11-27 en macOS. Lanzó la app en el Terminal panel sobre una carpeta temporal y, con `fn+Delete` y "Yes" sobre `borrame-vg-notebook.md`, el fichero desapareció del disco y del árbol y **apareció en la Papelera del sistema**. Nota de uso: en un Mac, la tecla `Delete` sola es retroceso; el borrado del explorador usa el borrado hacia delante (`fn+Delete` o ⌦).
