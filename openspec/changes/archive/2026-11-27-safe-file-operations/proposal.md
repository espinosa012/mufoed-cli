# Proposal

## Why

Tras `csv-data-integrity`, el contenido de los ficheros ya no se corrompe, pero las **operaciones** sobre ficheros siguen pudiendo perder trabajo:

- Al borrar un fichero desde el explorador, su pestaña sigue abierta, y un `Ctrl+S` lo vuelve a crear (C6). Si se borra un directorio, sus ficheros abiertos tampoco se cierran.
- El borrado es permanente, sin papelera (C7).
- Las escrituras no son atómicas: un fallo a mitad trunca el fichero o `config.json` (C8).
- "Guardar como" no registra la nueva ruta, así que reabrirla duplica la pestaña. Además sobrescribe ficheros existentes sin preguntar y no comprueba si el destino ya está abierto en otra pestaña (B1).
- El registro de ficheros abiertos se hace de forma asíncrona, así que dos aperturas rápidas pueden duplicar la pestaña (B2).

Es la segunda parte de la fase 1 de `notes/analisis-2026-11-27.md` (§2, §3 y §11).

## What Changes

- **Borrado a la papelera**:
  - "Yes" en el diálogo de borrado mueve el fichero o directorio a la papelera del sistema, en lugar de borrarlo para siempre.
  - Si la papelera no está disponible (por ejemplo, en un volumen de red), se muestra el motivo y se pregunta si borrar **definitivamente**. "No" o `Esc` no borran nada.
  - Borrar un enlace simbólico borra el enlace, nunca su destino.
- **Borrar lo que está abierto**:
  - Al borrar un fichero, o un directorio con ficheros abiertos dentro, se cierran sus pestañas.
  - Si alguna tiene cambios sin guardar, el diálogo de confirmación lo indica nombrando esos ficheros, y confirmar descarta los cambios.
- **Escritura atómica**: guardar un fichero (texto o CSV) y guardar `config.json` escriben primero en un temporal del mismo directorio y lo sustituyen de una vez. Así, un fallo nunca deja el fichero a medias. Se conservan los permisos del fichero, y guardar a través de un enlace simbólico escribe en su destino sin reemplazar el enlace.
- **Guardar como**:
  - Tras guardar un fichero sin título, la pestaña queda registrada con su ruta y reabrir ese fichero activa la misma pestaña.
  - Si el destino ya existe, se pide confirmación antes de sobrescribir.
  - Si el destino ya está abierto en otra pestaña, no se guarda y se avisa.
- **Registro inmediato**: un fichero cuenta como abierto desde el momento en que se pide abrirlo, no cuando termina de montarse su pestaña.
- **Dependencia nueva**: `send2trash`.

### Fuera de alcance

- La reescritura de los modales como `ModalScreen[T]` con `dismiss` y el flujo de salida como bucle `async` (`modal-screens-refactor`). Los diálogos nuevos siguen el patrón actual de callback.
- "Guardar como" para ficheros que ya tienen ruta (`Ctrl+Shift+S`, `tasklist.md` #12) y los problemas del autocompletado de rutas (B5).
- Detectar cambios externos en ficheros abiertos.
- Restaurar desde la papelera desde la aplicación.
- Errores de escritura de `config.json`: siguen sin notificarse al usuario, igual que hoy.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-explorer`: el borrado pasa a la papelera, con alternativa de borrado definitivo; cierra las pestañas afectadas; avisa de cambios sin guardar; los enlaces simbólicos se tratan como enlaces.
- `tab-management`:
  - "Una pestaña por fichero" se cumple también con aperturas rápidas y tras "guardar como".
  - "Guardar un fichero sin título" confirma la sobrescritura y rechaza un destino ya abierto.
  - Se añade un requisito nuevo de escritura atómica al guardar.
- `app-configuration`: se añade la escritura atómica de `config.json`.

## Impact

- **Código**:
  - `src/vg_notebook/app.py`: flujos de borrado y de "guardar como".
  - `src/vg_notebook/managers/tab_manager.py`: registro síncrono, cierre de pestañas bajo una ruta y consulta de qué pestañas tienen cambios bajo una ruta.
  - `src/vg_notebook/managers/file_manager.py`: escritura atómica y borrado.
  - `src/vg_notebook/managers/config_manager.py`: escritura atómica.
  - `src/vg_notebook/ui/modals/`: el diálogo de borrado lista los ficheros con cambios, y hay un diálogo de confirmación genérico para sobrescribir y para el borrado definitivo.
- **Dependencias**: se añade `send2trash` en runtime.
- **Usuarios**: lo borrado desde la app puede recuperarse desde la papelera del sistema.
