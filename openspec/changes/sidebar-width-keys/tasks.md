# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde. Guion: hoy `Ctrl+←/→` no cambian el ancho del explorador.

## 2. Implementación

- [ ] 2.1 Bindings y acciones en `AsciiDirectoryTree`, con límites y `WidthChanged` (D1)
- [ ] 2.2 Tests (`tests/test_sidebar_width.py`): ensanchar, estrechar, límites, se guarda y se restaura, y no interfiere con el filtro

## 3. Documentación

- [ ] 3.1 README, AGENTS.md y el análisis

## 4. Verificación

- [ ] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate sidebar-width-keys --strict`
- [ ] 4.2 Recorridos guionizados sin regresiones
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
