# Design

## Context

- `AsciiDirectoryTree` publica mensajes (`DeleteRequested`, `WidthChanged`) y la app los maneja. Escribir ya filtra, así que las teclas nuevas deben ser no imprimibles. `F2`, `F4` y `F7` no tienen binding en `Tree` ni en la app.
- `FilenamePromptModal(root, initial)` (título fijo "Save As") ofrece autocompletado de carpetas con `Tab` y devuelve el texto o `None`.
- `TabManager._open_files` asocia ruta y pestaña. `open_paths_under(target)` devuelve las abiertas bajo una ruta, y `update_tab_label(editor)` refresca el título.
- `EditorTextArea.set_language_for_path(path)` cambia el lenguaje sin tocar el estado de "sin guardar". `saved_as` marcaría el documento como guardado, así que no sirve para mover.
- Los diálogos de un paso usan `push_screen(modal, callback)`.

## Goals / Non-Goals

**Goals**
- Crear ficheros y carpetas, y renombrar o mover, con pestañas coherentes y sin perder cambios.

**Non-Goals**
- Copiar y operaciones múltiples.

## Decisions

### D1. Mensajes del árbol
Bindings con `priority=True` en `AsciiDirectoryTree`:

- `f4` → `CreateRequested(folder, is_dir=False)`;
- `f7` → `CreateRequested(folder, is_dir=True)`;
- `f2` → `RenameRequested(path)`.

`folder` es la ruta del nodo del cursor si es carpeta, su padre si es fichero, o la raíz si no hay cursor. Los comandos de la paleta calculan lo mismo con `sidebar.cursor_node`, mediante el método público `AsciiDirectoryTree.selected_path()`.

### D2. Diálogo
`FilenamePromptModal` gana dos parámetros:

- `title="Save As"`;
- `hint="Enter: Save | Tab: complete folder | Esc: Cancel"`.

La app abre:

- **Crear**: `title="New File"` o `"New Folder"`, con `initial` igual a la carpeta relativa a la raíz y `/` al final (vacío en la raíz).
- **Mover**: `title="Rename / Move"`, con `initial` igual a la ruta relativa actual.

Una ruta relativa se resuelve contra la raíz. `~` y las rutas absolutas también valen, como en "guardar como".

### D3. Operaciones de disco en `FileManager`
`file_manager.py` no importa widgets.

- **`create_file(path)`**: `mkdir(parents=True, exist_ok=True)` del padre y `path.touch(exist_ok=False)`.
- **`create_folder(path)`**: `mkdir(parents=True, exist_ok=False)`.
- **`move(source, target)`**: crea el padre del destino y hace `source.rename(target)`. Si falla con `EXDEV` (otro sistema de ficheros), usa `shutil.move`.

Lanzan `FileExistsError` u `OSError`. La app comprueba antes la raíz, el destino existente y "carpeta dentro de sí misma" (`source in target.parents`), y avisa.

### D4. Pestañas tras mover
`TabManager.move_open_paths(source, target) -> int`. Para cada ruta abierta igual a `source` o dentro de ella:

- calcula la nueva ruta (`target / ruta.relative_to(source)`);
- cambia la clave en `_open_files`;
- asigna `editor.file_path`;
- si es un `EditorTextArea`, llama a `set_language_for_path`;
- llama a `update_tab_label`.

`source` se resuelve igual que en `open_paths_under`.

## Risks / Trade-offs

- **Mover entre sistemas de ficheros** no es atómico (`shutil.move`). Se acepta.
- **Las rutas de la sesión y de los recientes** que apuntaban a lo movido quedan viejas. Al restaurar se saltan porque ya no existen.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
