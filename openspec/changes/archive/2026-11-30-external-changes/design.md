# Design

## Context

- `_build_editor(path)` crea el editor de un fichero, y `TabManager` asocia ruta y pestaña.
- Los editores no tienen un "recargar" común. `EditorTextArea` y `CsvEditor` construyen su estado al crearse, así que lo más simple y uniforme es sustituir el editor de la pestaña por uno nuevo.
- `ConfirmModal(message)` devuelve `bool` (`Esc` es "No"). Los diálogos de un paso usan `push_screen(modal, callback)`.
- La app guarda con `_save_content`, mueve con `_prompt_move` y restaura con `_restore_session`.

## Decisions

### D1. Firma en disco
`FileManager.disk_signature(path) -> tuple[int, int] | None` devuelve `(st_mtime_ns, st_size)`, o `None` si no existe o no se puede leer.

La app guarda `_disk_signatures: dict[Path, Signature | None]`:

- la registra al abrir (`_open_file_in_tab` y `_restore_session`) y tras cada guardado correcto (`_save_content`);
- al mover, cambia la clave de las rutas movidas.

### D2. Sondeo
- `on_mount` lanza `set_interval(2.0, self.check_disk_changes)`.
- `check_disk_changes()` olvida las rutas que ya no están abiertas. Para cada ruta abierta compara la firma actual con la guardada:
  - **Sin cambios:** nada.
  - **Firma nueva `None`** (borrado), la primera vez: avisa y guarda `None`, para no repetir el aviso.
  - **Firma distinta:** la guarda ya, para que el siguiente sondeo no repita la pregunta. Si el editor no tiene cambios sin guardar, llama a `_reload_tab`. Si los tiene, pregunta con `ConfirmModal`; "Sí" recarga.
- No hace nada mientras haya un diálogo abierto, para no encadenar preguntas.

### D3. Recargar sustituyendo el editor
`_reload_tab(path)` (un worker):

1. Guarda el cursor si es un `EditorTextArea`.
2. Construye el editor nuevo con `_build_editor`.
3. Hace `await TabManager.replace_editor(old, new)`, que en la misma pestaña quita el viejo, monta el nuevo y fija `pane.editor`. `_open_files` no cambia.
4. Restaura el cursor ajustado, actualiza el título, refresca la barra de estado y da el foco si es la pestaña activa.

Si hay una vista previa de Markdown abierta, se cierra: el editor nuevo empieza en texto.

## Risks / Trade-offs

- **La resolución de `mtime`** en algunos sistemas de ficheros es de 1 s o más. El tamaño ayuda, pero dos escrituras del mismo tamaño en el mismo segundo pueden no detectarse. Se acepta.
- **Sustituir el editor pierde el historial de deshacer** de esa pestaña. Al recargar desde disco es lo esperado.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
