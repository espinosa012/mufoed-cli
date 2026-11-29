# Proposal

## Why

Si un fichero abierto cambia en disco (otro editor, `git pull`, un script), vg-notebook no se entera. La pestaña sigue mostrando el texto viejo, y al guardar se pisan los cambios de fuera sin avisar (`notes/analisis-2026-11-27.md` §10, punto 8). Es el siguiente change de la fase 4.

## What Changes

- **Vigilancia.** Cada 2 segundos se comprueba si los ficheros abiertos han cambiado en disco. Se compara su firma (fecha de modificación y tamaño) con la de la última vez que la app los leyó o los guardó. Los guardados de la propia app no cuentan como cambio externo.
- **Pestaña sin cambios pendientes:** se recarga sola, con el cursor donde estaba (ajustado si el texto es más corto), y avisa con `Reloaded a.md (changed on disk)`.
- **Pestaña con cambios sin guardar:** pregunta `a.md changed on disk. Reload and lose your changes?`.
  - **Sí:** recarga.
  - **No:** conserva el texto. No vuelve a preguntar hasta el siguiente cambio en disco, y guardar escribe la versión de la app.
- **Fichero borrado en disco:** avisa una sola vez con `a.md was deleted on disk` y conserva la pestaña. Guardar lo vuelve a crear.
- Funciona con ficheros de texto, CSV (la pestaña vuelve a la vista de tabla) y PDF.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Sondeo cada 2 segundos, sin dependencias nuevas** (nada de `watchdog`). Comprobar la firma de unos pocos ficheros es despreciable.
- **Recargar sin preguntar si no hay cambios pendientes**, como hacen la mayoría de editores.
- **El autoguardado y las copias de respaldo quedan para otro change.**

### Fuera de alcance

- Autoguardado y copias de respaldo.
- Fusionar los cambios externos con los locales.
- Vigilar ficheros que no están abiertos (el explorador se refresca al crear o borrar desde la app).

## Capabilities

### New Capabilities

- `file-sync`: cómo reacciona la app a cambios en disco de los ficheros abiertos.

### Modified Capabilities

_Ninguna._

## Impact

- **Código**:
  - `FileManager.disk_signature(path)`;
  - `app.py`: firmas por ruta, intervalo de sondeo y `check_disk_changes()` (público, para los tests), registro al abrir, guardar, mover y restaurar, y `_reload_tab`;
  - `TabManager.replace_editor`.
- **Tests**: un fichero nuevo, `tests/test_external_changes.py`.
