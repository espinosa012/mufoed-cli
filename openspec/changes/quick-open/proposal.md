# Proposal

## Why

Para abrir un fichero hay que recorrer el árbol del explorador. En un proyecto con muchas carpetas es lento. Lo que se espera de un editor es una apertura rápida con búsqueda difusa (`notes/analisis-2026-11-27.md` §10, punto 4). Es el segundo change de la fase 4.

## What Changes

- **`Ctrl+O`, o "open file" en la paleta de comandos**, abre una paleta de ficheros (`Open file…`) con búsqueda difusa sobre la ruta relativa a la raíz del explorador.
  - Sin escribir nada, lista los ficheros por orden alfabético de ruta.
  - Elegir uno lo abre como si se eligiera en el explorador. Si ya está abierto, enfoca su pestaña sin duplicarla.
- **Qué ficheros aparecen**: todos los que hay bajo la raíz del explorador, salvo los de carpetas ocultas (`.git`, `.venv`…) y los de `__pycache__` y `node_modules`.
  - Los ficheros ocultos sí aparecen (`.env`), porque son un tipo de fichero que el editor trata.
  - No se siguen enlaces simbólicos a carpetas, para evitar bucles.
  - Como mucho se listan 20 000 ficheros.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **`Ctrl+O`**, porque `Ctrl+P` ya es la paleta de comandos.
- **Reutilizar la `CommandPalette` de Textual** con un proveedor propio, en lugar de un diálogo nuevo. Eso da la búsqueda difusa, el resaltado y la navegación con el teclado.
- **Saltar carpetas ocultas pero no ficheros ocultos.**

### Fuera de alcance

- Ficheros recientes y orden por uso.
- Filtrar el árbol del explorador mientras se escribe: lo cubre el change `sidebar-filter`.
- Excluir según `.gitignore`.

## Capabilities

### New Capabilities

- `quick-open`: abrir un fichero del proyecto buscándolo por su ruta.

### Modified Capabilities

_Ninguna._

## Impact

- **Código**:
  - `FileManager.list_project_files(root, limit)`;
  - `ui/commands.py`: `file_open_provider(root)`, el mensaje `OpenFileRequested` y el comando "open file" en `EditorCommandProvider`;
  - `app.py`: la binding `ctrl+o` → `quick_open` y el manejador `on_open_file_requested`;
  - `KeyEnum.CTRL_O`.
- **Tests**: un fichero nuevo, `tests/test_quick_open.py`.
