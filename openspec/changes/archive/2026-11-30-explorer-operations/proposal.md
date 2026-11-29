# Proposal

## Why

Desde el explorador solo se puede abrir y borrar. Para crear un fichero o una carpeta, o para renombrar o mover algo, hay que salir al terminal (`notes/analisis-2026-11-27.md` §10, punto 6). Es el siguiente change de la fase 4.

## What Changes

- **Teclas en el explorador**, sobre la entrada del cursor:
  - **`F4` (nuevo fichero)**: pide un nombre, ya relleno con la carpeta seleccionada (o la del fichero seleccionado). Crea el fichero vacío, con las carpetas intermedias que falten, y lo abre.
  - **`F7` (nueva carpeta)**: lo mismo, pero crea una carpeta.
  - **`F2` (renombrar o mover)**: pide la nueva ruta, ya rellena con la actual, relativa a la raíz. Sirve tanto para renombrar como para mover a otra carpeta.

  Son teclas no imprimibles porque escribir ya filtra el árbol (`sidebar-filter`).
- **Comandos de la paleta** con lo mismo, sobre la entrada seleccionada en el explorador: "new file in explorer", "new folder" y "rename or move".
- **El diálogo** es el de "guardar como", con su título ("New File", "New Folder", "Rename / Move") y el autocompletado de carpetas con `Tab`. `Esc` cancela.
- **Errores**, sin cambiar nada:
  - destino que ya existe;
  - mover una carpeta dentro de sí misma;
  - renombrar la raíz del explorador;
  - nombre vacío;
  - errores del sistema de ficheros.
- **Pestañas abiertas al renombrar o mover.** Las de ese fichero, o de ficheros dentro de esa carpeta, pasan a la nueva ruta y su título se actualiza. Los cambios sin guardar se conservan y el lenguaje sigue a la nueva extensión.
- Tras cada operación, el explorador se refresca, también con un filtro activo.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **`F2` / `F4` / `F7`.** `F7` para carpetas y `F2` para renombrar son convenciones de los gestores de ficheros.
- **Un solo diálogo para renombrar y mover.**
- **Crear las carpetas intermedias** al crear un fichero.

### Fuera de alcance

- Copiar, duplicar, y arrastrar y soltar.
- Operaciones sobre varias entradas a la vez.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-explorer`: se añaden "Crear desde el explorador" y "Renombrar o mover".

## Impact

- **Código**:
  - `AsciiDirectoryTree`: bindings y mensajes `CreateRequested` / `RenameRequested`;
  - `FilenamePromptModal(title=, hint=)`;
  - `FileManager.create_file`, `create_folder` y `move`;
  - `TabManager.move_open_paths`;
  - `app.py`: flujos y comandos.
- **Tests**: un fichero nuevo, `tests/test_explorer_operations.py`.
