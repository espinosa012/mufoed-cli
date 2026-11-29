# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy escribir con el foco en el explorador no filtra.

## 2. Implementación

- [x] 2.1 `list_project_files(..., include_dirs=)` (D1), con tests
- [x] 2.2 Estado y teclas del filtro en `AsciiDirectoryTree` (D2)
- [x] 2.3 Pintar los resultados: ancestros, resaltado, cursor, título y clase `-filtering` (D3)
- [x] 2.4 Restaurar el árbol con `reload_node`: carpetas desplegadas y cursor (D4)
- [x] 2.5 `reload()` con filtro (D5)
- [x] 2.6 Tests (`tests/test_sidebar_filter.py`), con teclas reales en la app y en una `App` vacía:
  - empezar el filtro, título y contador;
  - ancestros y resaltado;
  - `Enter` abre el fichero;
  - `Backspace` hasta vaciar;
  - `Esc` restaura las carpetas desplegadas;
  - el espacio sin filtro;
  - `Supr` y guardar con el filtro activo.

## 3. Documentación

- [x] 3.1 README, AGENTS.md y el punto 4 de §10 del análisis

## 4. Verificación

- [x] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate sidebar-filter --strict`
- [x] 4.2 Recorridos guionizados sin regresiones
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
