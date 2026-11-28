# Tasks

## 1. Línea base

- [x] 1.1 Ejecutar `uv run pytest -q`, `uv run ruff check` y `uv run pyright` en `refactor/document-model-and-messages`, y contar las supresiones con `grep -rc "TODO(document-model-and-messages)" src`. Anotar todo en "Línea base" al final de este fichero.

## 2. Contrato y mensajes

- [x] 2.1 Crear `src/vg_notebook/documents.py` con `EditableDocument`, `DocumentStateChanged`, `CloseRequested` y `ColumnWidthsChanged` (D1). Verificar con `uv run pyright` y con el test de importación de `test_package.py`.

## 3. Editores

- [x] 3.1 Hacer que `EditorTextArea` implemente el protocolo (D2): `untitled_name=` en el constructor, `display_name`, `text_to_save`, `write_newline`, `saved_as` y los mensajes en lugar de `hasattr(app, …)`. Que `CsvEditor` y `CsvRawEditor` hagan lo propio. Tests en `tests/test_documents.py`:
  - en una `App` mínima, editar publica `DocumentStateChanged` y `Ctrl+W` publica `CloseRequested`, para `EditorTextArea` y para la vista de texto CSV;
  - ensanchar una columna de un `CsvEditor` con ruta publica `ColumnWidthsChanged`;
  - `isinstance(editor, EditableDocument)` es verdadero para ambos.

## 4. Explorador y paleta

- [x] 4.1 Hacer que `AsciiDirectoryTree` acepte `width=` y publique `DeleteRequested` y `WidthChanged` (D3). Que `SettingsCommandProvider` use `run_action` (D4). Tests en una `App` mínima: el ancho inicial se aplica, `Delete` sobre un nodo publica `DeleteRequested` con su ruta, y soltar tras redimensionar publica `WidthChanged`. Test de app: "settings" desde la paleta abre `SettingsModal`.

## 5. Capas

- [x] 5.1 Añadir `FileManager.save_document` (D5) y eliminar `save_editor` y `save_csv_editor` y los imports de widgets. Migrar sus tests. Añadir un test que compruebe con `ast` que `file_manager.py` no importa `vg_notebook.editor`, `vg_notebook.editors.csv_editor` ni `vg_notebook.ui`.
- [x] 5.2 Conectar en la app los manejadores de mensajes (D2–D4), con `prompt_delete` vía `DeleteRequested`, y eliminar `update_tab_label` y `action_prompt_delete_path` de la app. Tipar `TabManager` y `EditorTabPane` con `EditableDocument`, eliminar `get_current_editor` y quitar los `getattr` (D6). Test: `Ctrl+W` en el editor cierra exactamente una pestaña.

## 6. Documentación

- [x] 6.1 Actualizar `AGENTS.md`: mensajes en lugar de `hasattr`, el contrato `EditableDocument` y `save_document`. Quitar de la política de supresiones la referencia a `document-model-and-messages`. Verificar que `grep -rn "TODO(document-model-and-messages)" src AGENTS.md` no devuelve nada.

## 7. Verificación final

- [x] 7.1 En un clon limpio: `uv sync --locked`, ruff (check y format), pyright con 0 errores, `pytest -q` y `pre-commit run --all-files`, todo en verde. Las supresiones de pyright en `src` deben ser solo las 3 de `TODO(language-registry)`.
- [x] 7.2 Repetir contra este código los recorridos guionizados de los changes anteriores (arranque, pestañas, CSV, ficheros y borrado, con la papelera sustituida). Deben dar el mismo resultado que en sus changes.
- [x] 7.3 Ejecutar `openspec validate document-model-and-messages --strict` y `openspec validate --specs --strict`.

## Workflow follow-up

- Commits por bloque en `refactor/document-model-and-messages`.
- Archivar con `/opsx:archive`; no hay specs que sincronizar.
- Siguientes changes: `modal-screens-refactor` y `language-registry`.

## Línea base

- 2026-11-27, rama `refactor/document-model-and-messages` (a30abb7): pytest da `397 passed in 40.65s`; ruff sin avisos; pyright `0 errors, 47 warnings, 0 informations`; `TODO(document-model-and-messages)` en `src`: **10**.

## Notas de implementación

- **D1**: el miembro del protocolo es `is_read_only` en lugar de `read_only`. El `read_only` de `TextArea` es un descriptor `Reactive[bool]` que pyright no acepta como `bool` en un `Protocol`.
- **D4**: `run_action` es una corrutina, así que el proveedor de la paleta la programa con `self.app.call_later(self.app.run_action, "open_settings")`.
- **D6, desviación**: `EditorTabPane.editor` conserva la unión concreta `EditorTextArea | CsvEditor`, porque el pane contiene un widget y la app necesita `focus()` y operaciones de widget que no son parte del contrato. `EditableDocument` se usa en todas las firmas de `TabManager` y de la app que tratan el documento.
- **`getattr` restantes**: los tres de `action_select_all`, `action_undo` y `action_redo` en la app comprueban si el widget tiene esa acción (`CsvEditor` no la tiene). No es duck typing de la app ni parte del contrato, así que se mantienen.
- **B20 sigue fuera de alcance**: `update_tab_label` mantiene el retorno temprano para pestañas sin ruta, con un comentario.
- **7.1**: en un clon limpio pasan ruff, el formato, pyright (0 errores), pytest (**410**, frente a 397 de la línea base) y los 9 hooks de pre-commit. Las supresiones `pyright: ignore` en `src` son **3**, todas `TODO(language-registry)`; antes eran 13.
- **7.2**: los recorridos guionizados de los changes anteriores, repetidos contra este código, dan el mismo resultado: `bootstrap-tooling` 24/24, `csv-data-integrity` 29/29 y `safe-file-operations` 21/21. No hay cambios de comportamiento.
- **7.3**: `openspec validate document-model-and-messages --strict` y `openspec validate --specs --strict` pasan.
