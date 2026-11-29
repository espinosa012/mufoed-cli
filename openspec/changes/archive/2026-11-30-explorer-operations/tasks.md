# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy `F2`, `F4` y `F7` no hacen nada en el explorador.

## 2. Implementación

- [x] 2.1 `FileManager.create_file`, `create_folder` y `move`, con tests (padres intermedios, existe, `EXDEV`)
- [x] 2.2 `FilenamePromptModal(title=, hint=)`
- [x] 2.3 `AsciiDirectoryTree`: `selected_path()`, bindings `F2` / `F4` / `F7`, `CreateRequested` y `RenameRequested` (D1)
- [x] 2.4 `TabManager.move_open_paths` (D4)
- [x] 2.5 App: flujos de crear y mover con sus validaciones (D2, D3), refresco del explorador y comandos de la paleta

## 3. Tests

- [x] 3.1 `tests/test_explorer_operations.py`:
  - crear fichero, que se abre;
  - crear carpeta;
  - el destino ya existe;
  - cancelar;
  - renombrar un fichero abierto con cambios;
  - mover una carpeta con ficheros abiertos y guardar;
  - carpeta dentro de sí misma;
  - la raíz;
  - los comandos de la paleta;
  - el filtro activo.

## 4. Documentación

- [x] 4.1 README, AGENTS.md y el punto 6 de §10 del análisis

## 5. Verificación

- [x] 5.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate explorer-operations --strict`
- [x] 5.2 Recorridos guionizados sin regresiones
- [x] 5.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
