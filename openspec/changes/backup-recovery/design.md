# Design

## Context

- Los documentos implementan `EditableDocument` (`file_path`, `display_name`, `dirty`, `is_read_only`, `text_to_save()`), y `TabManager.documents()` los lista.
- `EditorTextArea` es sucio cuando su texto difiere de `_initial_text`. `CsvEditor` lo es cuando el texto de su `CsvDocument` difiere de `saved_text` (`CsvDocument.set_text`).
- `config.json` y el resto del estado viven en la carpeta de trabajo, y los tests hacen `chdir` a `tmp_path`.
- Al arrancar, la app abre el fichero de arranque o restaura la sesión en un worker (grupo `session`).

## Decisions

### D1. `managers/backup_manager.py` (sin Textual)
`BackupManager(folder, pid=os.getpid())` y `Backup(key, path, name, text, pid, file)`.

- `write(key, path, name, text)` escribe JSON (`{"path", "name", "text", "pid"}`) en `<pid>-<key>.json` con `atomic_write_text`, y crea la carpeta si hace falta.
- `remove(key)` y `clear()` borran las copias propias.
- `orphans()` devuelve las copias legibles cuyo PID no es el propio y no está vivo. La comprobación es `os.kill(pid, 0)`: `ProcessLookupError` significa que ha muerto y `PermissionError` que está vivo. Los JSON corruptos se ignoran.
- `discard(backups)` borra esos ficheros.

`BACKUP_FOLDER = ".vg-notebook-backups"`, relativa a la carpeta de trabajo.

### D2. Copia periódica
`set_interval(BACKUP_SECONDS = 5, backup_unsaved)`. `backup_unsaved()` es público, para los tests:

- la clave de un documento es `f"{id(document):x}"`, que sigue al documento aunque cambie de nombre;
- para los documentos sucios que no son de solo lectura, escribe si el texto cambió respecto a lo último copiado (`_backed_up[key]`);
- borra las claves que ya no están (documentos guardados o cerrados);
- un `OSError` se avisa una sola vez.

### D3. Salida
En `_quit_flow`, justo antes de `exit()` (después de guardar la sesión), `backups.clear()`. Si se cancela la salida, no se borra nada.

### D4. Recuperación
`on_mount` lanza el worker `_recover_backups()`:

1. Espera a que termine la restauración de la sesión, si la hay.
2. Si hay huérfanas, pregunta con `ConfirmModal`. Al responder que no, `discard`.
3. Al responder que sí, por cada copia:
   - Con una ruta existente: construye el editor desde disco con el texto recuperado:
     - texto: `_build_editor` y, ya montado, `editor.replace(texto, inicio, fin)`, que lo deja sucio y deshace a la versión del disco;
     - CSV: `_create_csv_editor(path, text=...)` llama a `document.set_text`.

     Si la ruta ya está abierta, `tab_manager.replace_editor`; si no, `add_tab_async`.
   - Sin ruta, o con una ruta que ya no existe: `EditorTextArea("", file_path=ruta o None, untitled_name=...)` y `replace` tras montarlo. Una ruta que ya no existe conserva su lenguaje.
4. Después, `discard` de las huérfanas. La siguiente copia periódica las vuelve a escribir con el PID propio.

### D5. `.gitignore`
Añade `.vg-notebook-backups/`.

## Risks / Trade-offs

- **Reutilización de PID**: si el sistema da a otro proceso el PID de la instancia caída, sus copias no se ofrecen hasta que ese proceso termina. Es un caso raro, y el resultado es esperar, no perder datos.
- **Hasta 5 s de trabajo** se pueden perder si el cierre anómalo ocurre justo después de escribir.
- **Ficheros grandes** se copian enteros, pero solo cuando cambian.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
