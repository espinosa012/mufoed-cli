# Proposal

## Why

Los widgets se comunican con la aplicación adivinando qué métodos tiene (`hasattr(self.app, "update_tab_label")`, `self.app.config_manager`…). Además, la app trata los editores mediante `getattr(editor, "dirty", False)`, sin un contrato tipado, y `FileManager`, la capa de E/S, importa los widgets de editor.

Esto hace que:

- los widgets no se puedan reutilizar ni probar sin `VgNotebookApp`;
- haya 10 supresiones `pyright: ignore` pendientes (`TODO(document-model-and-messages)`);
- un cambio de nombre en la app rompa los widgets en silencio.

Es el primer change de la fase 2 de `notes/analisis-2026-11-27.md` (§4.1–4.3). Va antes que `modal-screens-refactor` y `language-registry` porque deja un contrato estable sobre el que construirlos.

## What Changes

- **Contrato de documento editable**: un `Protocol` (`EditableDocument`) que cumplen `EditorTextArea` y `CsvEditor`, con ruta, nombre a mostrar (incluido el de los ficheros sin título), estado de modificación, texto a guardar y "marcar como guardado". La app, `TabManager` y `FileManager` trabajan con ese contrato, sin `getattr` ni comprobaciones de tipo para estos datos.
- **Mensajes de Textual en lugar de duck typing**:
  - `DocumentStateChanged`: el editor avisa de que cambió su estado de modificación o su ruta, y la app actualiza la etiqueta de la pestaña.
  - `CloseRequested`: el editor pide cerrar su pestaña con `Ctrl+W`.
  - `ColumnWidthsChanged`: el editor CSV avisa de nuevos anchos, y la app los persiste.
  - `AsciiDirectoryTree.DeleteRequested` y `AsciiDirectoryTree.WidthChanged`: el explorador pide borrar o informa de su nuevo ancho.
  - El explorador recibe su ancho inicial por constructor.
  - La paleta de comandos ejecuta la acción por nombre (`run_action`).
- **Capas**: `FileManager` deja de importar widgets y guarda cualquier `EditableDocument`. `TabManager` deja de importar `EditorTextArea` y se elimina el método muerto `get_current_editor`.
- **Tipado**: se eliminan las 10 supresiones `TODO(document-model-and-messages)`. Quedan solo las 3 de `get_language`, que son de `language-registry`.

### Fuera de alcance

- Reescribir los modales con `ModalScreen[T]` y `dismiss` (`modal-screens-refactor`).
- Un modelo de texto independiente de `TextArea` (encoding, fin de línea). El `Document` de Textual ya cubre el editor de texto; se revisará si `language-registry` o la detección de cambios externos lo necesitan.
- Rendimiento del estado de modificación (§6). `TextArea.text` ya reconstruye el texto completo en cada acceso, y un contador de ediciones no sirve porque la spec exige que editar y deshacer quite el `*`. Requiere medir primero; queda para un change propio.
- B20: las pestañas sin título no muestran `*` (incumple la spec base). Arreglarlo cambiaría lo que ve el usuario, así que se deja para un change con su delta de spec. El contrato nuevo (`display_name`) lo facilita.
- Cualquier cambio de comportamiento visible: atajos, diálogos, etiquetas y flujos siguen exactamente igual.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

_Ninguna._ Es una refactorización interna sin cambios de comportamiento observable (`skip_specs: true`). Las specs vigentes de `tab-management`, `file-explorer`, `text-editing`, `csv-editing` y `app-configuration` son el contrato que debe seguir cumpliéndose, y la suite existente es la que lo comprueba.

## Impact

- **Código**:
  - Nuevo `src/vg_notebook/documents.py` con el protocolo y los mensajes.
  - Cambian `editor.py`, `editors/csv_editor.py`, `app.py`, `managers/file_manager.py`, `managers/tab_manager.py`, `ui/widgets/ascii_directory_tree.py` y `ui/commands.py`.
- **Tests**: los existentes deben pasar sin cambiar sus expectativas, salvo los que dependan de internos eliminados. Se añaden tests de que cada widget funciona en una `App` mínima, sin `VgNotebookApp`, y emite sus mensajes.
- **Dependencias**: ninguna.
