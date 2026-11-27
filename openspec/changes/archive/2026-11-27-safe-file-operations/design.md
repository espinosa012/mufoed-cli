# Design

## Context

Estado actual del código, todo en `src/vg_notebook/`:

- **Borrado** (`app.py`, `action_prompt_delete_path` y `_delete_path`):
  - Usa `shutil.rmtree` o `unlink` directamente.
  - Después llama a `tab_manager.remove_file_from_tracking(path)` y **luego** a `close_tab_by_file_path(path)`. Esta segunda busca el pane en `_open_files`, que ya se vació, así que nunca cierra nada (C6).
  - Solo intenta cerrar pestañas cuando lo borrado es un fichero.
  - `target_path.exists()` es falso para un enlace simbólico roto, que por tanto no se puede borrar.
  - `rmtree` sobre un enlace a un directorio lanza `OSError`.
- **Registro de abiertos** (`managers/tab_manager.py`, `add_tab`): `_open_files[path] = pane_id` se asigna dentro del worker asíncrono, después de `add_pane` y `mount` (B2).
- **"Guardar como"** (`app._prompt_filename_and_save`): resuelve la ruta, guarda con `_save_content` y no actualiza `_open_files` ni comprueba si el destino existe o está abierto (B1).
- **Escritura**:
  - `FileManager.write_text_file` usa `path.write_text`.
  - `save_csv_editor` usa `open("w", newline="")`.
  - `ConfigManager._save_config` usa `write_text`.

  Ninguna es atómica (C8).
- **Modales**: siguen el patrón `callback` + `app.pop_screen()`. `DeleteConfirmModal(path, callback)` muestra solo el nombre.

Motivación: `proposal.md`. Comportamiento exigido: `specs/file-explorer`, `specs/tab-management` y `specs/app-configuration`.

## Goals / Non-Goals

**Goals:**

- Un único punto de escritura atómica usado por todos los guardados.
- Un único punto de borrado (papelera, con alternativa de borrado definitivo) que trate bien los enlaces simbólicos.
- Que `TabManager` sea la única fuente de verdad sobre qué ruta está abierta y en qué pane, y que nunca quede desincronizado.

**Non-Goals:**

- Cambiar el patrón de los modales (`modal-screens-refactor`).
- Probar la papelera real del sistema en la suite automática: los tests sustituyen `send2trash`. Mover ficheros a la papelera real del usuario en cada ejecución de tests es inaceptable.
- Conservar el propietario o grupo del fichero, ni los enlaces duros, al reemplazarlo (ver Risks).

## Decisions

### D1. `atomic_write_text` en `managers/atomic_write.py`

```python
def atomic_write_text(path: Path, content: str, *, encoding="utf-8", newline: str | None = None) -> None
```

1. **Destino**: `target = path.resolve()` si `path` es un enlace simbólico (escribe en el fichero al que apunta y conserva el enlace); en otro caso, `target = path`.
2. **Temporal**: `tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")`. Se escribe con `os.fdopen(fd, "w", encoding=..., newline=...)`, seguido de `flush` y `os.fsync`.
3. **Permisos**:
   - Si `target` existe, se copian sus bits de modo con `os.chmod`.
   - Si no existe, se aplica `0o666 & ~umask`, porque `mkstemp` crea con `0o600` y los ficheros nuevos cambiarían de permisos respecto a hoy.
4. **Sustitución**: `os.replace(tmp, target)`. Ante cualquier excepción se borra el temporal y se relanza.
5. **Alternativa**: si `mkstemp` falla con `PermissionError` porque el directorio no permite crear ficheros pero el fichero sí es escribible, se escribe directamente (no atómico). Así no se pierde la capacidad de guardar que existe hoy. La spec "Escritura atómica al guardar" lo recoge como excepción.

Usos:

- `FileManager.write_text_file` (`newline=None`, igual que hoy).
- `FileManager.save_csv_editor` (`newline=""`, que conserva los fines de línea del documento).
- `ConfigManager._save_config`.

**Alternativa descartada:** la librería `atomicwrites`. Está archivada y no conserva permisos; son veinte líneas de stdlib.

### D2. Borrado: `FileManager.trash` y `FileManager.delete_permanently`

- `trash(path)` llama a `send2trash.send2trash(path)`. send2trash mueve la entrada de directorio, de modo que un enlace se trata como enlace en todas las plataformas. Los errores (`OSError`, incluido `TrashPermissionError`) se propagan.
- `delete_permanently(path)`:
  - enlace simbólico o fichero: `path.unlink()`;
  - directorio real: `shutil.rmtree(path)`.
- La comprobación de existencia en `action_prompt_delete_path` pasa a `path.exists() or path.is_symlink()`.

**Alternativa descartada:** implementar la papelera a mano (`~/.Trash`, especificación freedesktop). Es frágil y depende de la plataforma.

### D3. Flujo de borrado en la app

`action_prompt_delete_path`:

1. Calcula `affected = tab_manager.open_paths_under(target)` y `dirty = [p for p in affected if editor(p).dirty]`.
2. Abre `DeleteConfirmModal(target, dirty_names=[p.name …])`. El modal añade una línea "Unsaved changes in: a.md, b.md" cuando la lista no está vacía.
3. Si se confirma, ejecuta `_delete_path(target)`:
   - Intenta `trash`. Si funciona, llama a `_finish_delete`.
   - Si falla con `OSError` como `e`, abre `ConfirmModal(f"Cannot move '{name}' to trash: {e}. Delete permanently?")`.
     - "Yes": llama a `delete_permanently`. Si funciona, `_finish_delete`; si no, notifica "Delete failed" y no cierra pestañas.
     - "No": no hace nada.
4. `_finish_delete(target)`:
   - Notifica "Deleted <name>".
   - Llama a `tab_manager.close_tabs_under(target)`, que cierra sin preguntar porque ya se confirmó y saca las rutas del registro.
   - Refresca la barra lateral.

Para calcular qué queda "bajo `target`":

- Si es un **enlace simbólico**, solo cuenta la ruta del propio enlace sin resolver. Las pestañas abiertas a través del enlace están registradas con la ruta resuelta y su fichero sigue existiendo, así que no se cierran.
- En otro caso, se usa `target.resolve()`, y cuenta toda ruta registrada igual a ella o que la tenga como ancestro.

**`ConfirmModal`** (nuevo, en `ui/modals/confirm_modal.py`) es genérico: mensaje, Yes/No y Esc = No. Sigue el mismo patrón de callback que `DeleteConfirmModal`, y este se mantiene compatible: `dirty_names` es opcional.

### D4. `TabManager` como registro síncrono

- `add_tab(content, label, file_path)` registra `_open_files[file_path] = pane_id` **antes** de lanzar el worker (B2). `is_file_open` es verdadero de inmediato.
- `register_saved_path(editor, path)`: localiza el pane del editor y registra `path`. Si el editor tenía otra ruta registrada, la quita. Se llama desde `_save_content` cuando la ruta del editor cambia (el caso de "guardar como").
- `open_paths_under(path) -> list[Path]` y `editor_for_path(path)` dan soporte a D3.
- `close_tabs_under(path)` elimina cada pane con `run_worker(tabs.remove_pane(...))` y saca las rutas del registro de forma síncrona.
- `remove_file_from_tracking` y `close_tab_by_file_path` se sustituyen por `close_tabs_under`. Se eliminan, con sus usos y tests actualizados.

### D5. "Guardar como" con comprobaciones

En el callback de `_prompt_filename_and_save`, tras resolver `file_path`:

1. Si `tab_manager.is_file_open(file_path)` y el editor registrado no es este, se avisa "'<name>' is already open in another tab" y no se guarda.
2. Si `file_path.exists()`, se abre `ConfirmModal("'<name>' already exists. Overwrite?")`. "Yes" continúa con el guardado; "No" no hace nada.
3. Se guarda con `_save_content`. Si va bien, `register_saved_path` y, si lo hay, `after_save(True)`.

Con "No", `after_save` no se invoca, así que el flujo de cerrar o salir se detiene y la pestaña sigue abierta con sus cambios. Es coherente con "Cancelar el guardado".

### D6. Dependencias

`send2trash>=1.8` en `[project].dependencies`, con `uv lock`.

## Risks / Trade-offs

- [Los tests no pueden ejercitar la papelera real] → Los tests sustituyen `FileManager.trash` (o `send2trash.send2trash`) para cubrir el éxito y el fallo. Un test aparte comprueba que `trash` delega en `send2trash` con la ruta. El borrado real a la papelera se verifica a mano en la verificación final (11.x), con un fichero temporal creado para ello.
- [`os.replace` crea un inodo nuevo: se pierden los enlaces duros, y el propietario o grupo pasa a ser el usuario actual] → Es aceptable para un editor personal (igual que hacen vim con `backupcopy=no` y muchos editores). Queda documentado.
- [La alternativa no atómica (D1.5) contradice parcialmente la garantía] → Solo se activa si el directorio no permite crear ficheros. Queda recogida en la spec y con test.
- [Cerrar pestañas con cambios tras borrar pierde esos cambios] → Lo decidió el usuario. El diálogo los nombra antes de confirmar, y los ficheros pueden recuperarse de la papelera, aunque los cambios no guardados no.
- [send2trash en macOS sin pyobjc usa una API heredada] → Está soportada por send2trash 1.8. Si fallara, el usuario ve el motivo y la alternativa de borrado definitivo.

## Migration Plan

- No hay migración de datos.
- Usuarios: el borrado pasa a la papelera, así que el espacio no se libera hasta vaciarla. Se indica en el README.
- Rollback: revertir los commits del change.
