# Design

## Context

Puntos de acoplamiento actuales, cada uno con un `pyright: ignore` y `TODO(document-model-and-messages)`:

| Dónde | Qué hace |
|---|---|
| `editor.py` (×2) | `app.update_tab_label(self)` al cambiar el estado de modificación y en `mark_saved` |
| `editor.py`, `editors/csv_editor.py` (`CsvRawEditor`) | `self.app.action_close_tab()` con `Ctrl+W` |
| `editors/csv_editor.py` | `app.update_tab_label(self)` y `self.app.config_manager.set_column_widths(...)` |
| `ui/widgets/ascii_directory_tree.py` (×3) | lee y escribe `self.app.config_manager.sidebar_width` y llama a `self.app.action_prompt_delete_path()` |
| `ui/commands.py` | `app.action_open_settings()` |

Además:

- `FileManager.save_editor` y `save_csv_editor` importan los widgets. `save_editor` mueve el cursor, cambia el lenguaje y marca como guardado, es decir, hace trabajo propio del widget.
- `TabManager` importa `EditorTextArea` solo para `get_current_editor`, que no se usa.
- `app.py` despacha el guardado con `isinstance(content, CsvEditor)` y usa `getattr(…, "dirty"/"file_path"/"untitled_name")`.

Motivación y alcance: `proposal.md`. No hay delta de specs (`skip_specs: true`); el comportamiento lo fijan las specs vigentes.

## Goals / Non-Goals

**Goals:**

- Ningún widget accede a atributos de `VgNotebookApp`, y cada uno funciona en una `App` mínima.
- La E/S (`FileManager`) no depende de ningún widget.
- Un contrato tipado y comprobado por pyright para todo lo que la app necesita de un editor.
- Cero `TODO(document-model-and-messages)`.

**Non-Goals:**

- Cambiar comportamiento, textos, atajos o el orden de los flujos.
- Arreglar B20 (que las pestañas sin título no muestren `*`).

## Decisions

### D1. `vg_notebook/documents.py`: protocolo y mensajes

```python
@runtime_checkable
class EditableDocument(Protocol):
    file_path: Path | None
    @property
    def display_name(self) -> str: ...       # nombre del fichero, o "untitled-N"
    @property
    def dirty(self) -> bool: ...
    @dirty.setter
    def dirty(self, value: bool) -> None: ... # el flujo de descartar usa dirty = False
    @property
    def read_only(self) -> bool: ...
    def text_to_save(self) -> str: ...
    write_newline: str | None                 # None: traducción normal; "": literal (CSV)
    def saved_as(self, path: Path) -> None: ... # tras escribir: ruta, lenguaje, cursor, mark_saved

class DocumentStateChanged(Message):          # bubble=True
    def __init__(self, document: EditableDocument) -> None
class CloseRequested(Message): ...
class ColumnWidthsChanged(Message):
    def __init__(self, file_path: Path, widths: list[int]) -> None
```

- Los mensajes son clases de nivel superior para que los dos editores compartan el mismo tipo. Los manejadores de la app son `on_document_state_changed`, `on_close_requested` y `on_column_widths_changed`.
- **Alternativa descartada:** mensajes anidados en cada widget (`EditorTextArea.StateChanged`, …). Duplicaría los manejadores en la app para un mismo concepto.

### D2. Editores

- **`EditorTextArea`**:
  - Acepta `untitled_name=` en el constructor (la app deja de asignarlo desde fuera).
  - Implementa `display_name`, `text_to_save()` (= `self.text`) y `write_newline = None`.
  - Implementa `saved_as(path)` con la lógica que hoy está en `FileManager.save_editor`: conserva el cursor, asigna la ruta, aplica `set_language_for_path` y `mark_saved`.
  - Sustituye `app.update_tab_label(self)` por `self.post_message(DocumentStateChanged(self))`, y `action_request_close_tab` por `post_message(CloseRequested())`.
- **`CsvEditor`**:
  - Implementa el protocolo: `read_only` es siempre `False`, `text_to_save()` devuelve `document.text`, `write_newline = ""` y `saved_as` asigna la ruta y llama a `mark_saved`.
  - `_notify_change` publica `DocumentStateChanged`.
  - `_save_column_widths` publica `ColumnWidthsChanged(file_path, widths)` si hay ruta.
  - `CsvRawEditor.action_request_close_tab` publica `CloseRequested`.
- La app los recibe en `on_document_state_changed` (llama a `tab_manager.update_tab_label`), `on_close_requested` (llama a `action_close_tab`) y `on_column_widths_changed` (llama a `config_manager.set_column_widths`).

Los mensajes se procesan en la siguiente vuelta del bucle, no de forma síncrona. Las etiquetas se actualizan una iteración más tarde; los tests ya esperan con `pilot.pause()`. El estado que usan los flujos de guardar, cerrar y salir (`dirty`) sigue siendo síncrono, porque no pasa por mensajes.

### D3. Explorador

`AsciiDirectoryTree(path, *, width: int | None = None, …)`:

- Aplica `width` en `on_mount`; la app le pasa `config_manager.sidebar_width`.
- Al soltar el ratón tras redimensionar, publica `AsciiDirectoryTree.WidthChanged(width)`, que la app persiste.
- `action_request_delete_path` publica `AsciiDirectoryTree.DeleteRequested(path)` con la ruta del nodo bajo el cursor (si la tiene), y la app llama a `prompt_delete(path)`.

Así la app deja de leer el cursor del árbol, y `action_prompt_delete_path` se elimina. El atajo `Delete` sigue siendo del árbol.

Aquí sí se anidan los mensajes en la clase (`AsciiDirectoryTree.WidthChanged`) porque son propios de ese widget.

### D4. Paleta de comandos

`SettingsCommandProvider._open_settings` pasa a llamar a `self.app.run_action("open_settings")`. Es API pública de Textual, resuelve la acción por nombre y no necesita conocer la clase de la app.

### D5. `FileManager` sin widgets

- `FileManager.save_document(document: EditableDocument, path: Path)`: `atomic_write_text(path, document.text_to_save(), newline=document.write_newline)` y después `document.saved_as(path)`.
- Se eliminan `save_editor` y `save_csv_editor`, y sus tests pasan a `save_document`.
- `file_manager.py` deja de importar `EditorTextArea` y `CsvEditor`. Solo importa `CsvDocument` (modelo puro) y `atomic_write`.
- `app._save_content` llama a `save_document` sin `isinstance`.

### D6. `TabManager` y la app con tipos

- `TabManager` usa `EditableDocument` en sus firmas.
- Se eliminan `get_current_editor` (sin usos) y el import de `EditorTextArea`.
- `getattr(x, "dirty", False)` y `getattr(x, "file_path", None)` pasan a acceso directo sobre `EditableDocument`.
- `EditorTabPane.editor` se tipa como `EditableDocument | None`.
- En la app, `isinstance(content, CsvEditor)` solo se mantiene donde es lógica de UI propia del CSV: la barra de estado y el cambio de vista.

### D7. Comprobación

- Un test por widget en una `App` mínima, sin `VgNotebookApp`:
  - `EditorTextArea` emite `DocumentStateChanged` al editar y `CloseRequested` con `Ctrl+W`.
  - `CsvEditor` emite `ColumnWidthsChanged`.
  - `AsciiDirectoryTree` emite `DeleteRequested` y `WidthChanged`, y aplica `width`.
- Un test de que `vg_notebook.managers.file_manager` no importa módulos de widgets (inspeccionando sus imports).
- `grep -rn "TODO(document-model-and-messages)" src` sin resultados, y pyright con 0 errores.

## Risks / Trade-offs

- [Pasar a mensajes vuelve asíncronas las actualizaciones de etiqueta y el cierre por `Ctrl+W`] → Los flujos que dependen del estado (`dirty`) no cambian. La suite actual (397 tests) y los recorridos guionizados de los changes anteriores se vuelven a ejecutar como verificación.
- [Doble `Ctrl+W`: la app también tiene su propio binding] → Hoy los dos acaban en `action_close_tab`. Con prioridad en el widget solo se dispara el binding del widget, lo que se comprueba con un test que verifica que `Ctrl+W` cierra una sola pestaña.
- [Tests acoplados a `save_editor`, `save_csv_editor` y `action_prompt_delete_path`] → Se migran a la API nueva sin cambiar lo que comprueban.

## Migration Plan

Refactorización interna: no hay migración de datos ni cambios para el usuario. Rollback: revertir los commits.
