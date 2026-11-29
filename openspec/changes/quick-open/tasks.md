# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy `Ctrl+O` no hace nada.

## 2. Implementación

- [x] 2.1 `FileManager.list_project_files` (D1), con tests:
  - carpetas ocultas, `__pycache__` y `node_modules`;
  - ficheros ocultos;
  - enlace simbólico a carpeta;
  - orden;
  - límite.
- [x] 2.2 `KeyEnum.CTRL_O`; `OpenFileRequested` y `file_open_provider` en `ui/commands.py` (D2, D3)
- [x] 2.3 App: binding `ctrl+o` → `quick_open`, `on_open_file_requested`, comando "open file"
- [x] 2.4 Tests en la app:
  - `Ctrl+O`, escribir y `Enter` abre el fichero;
  - un fichero ya abierto enfoca su pestaña;
  - sin texto se listan en orden;
  - el comando de la paleta existe.

## 3. Documentación

- [x] 3.1 README (atajo y qué se lista), AGENTS.md (proveedor, mensaje, `list_project_files`, fichero de tests) y el punto 4 de §10 del análisis

## 4. Verificación

- [x] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate quick-open --strict`
- [x] 4.2 Recorridos guionizados sin regresiones y guion: `Ctrl+O` abre un fichero
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
