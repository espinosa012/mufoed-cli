# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde.

## 2. Implementación

- [x] 2.1 `ConfigManager.autosave_seconds` (D1)
- [x] 2.2 `TabManager.documents()`; `_save_content(quiet=)`; `autosave()` y el intervalo (D2)
- [x] 2.3 Tests (`tests/test_autosave.py`):
  - autoguarda una pestaña con cambios;
  - sin nombre;
  - de solo lectura;
  - cambiado en disco;
  - con un diálogo abierto;
  - desactivado;
  - el mínimo de 2;
  - un error se avisa.

## 3. Documentación

- [x] 3.1 README, AGENTS.md y el análisis

## 4. Verificación

- [x] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate autosave --strict`
- [x] 4.2 Recorridos guionizados sin regresiones
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
