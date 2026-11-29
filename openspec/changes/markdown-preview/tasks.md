# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde. Guion: hoy `Ctrl+,` en un `.md` no hace nada.

## 2. Implementación

- [ ] 2.1 `EditorTabPane.preview` / `previewing` (D1)
- [ ] 2.2 `action_toggle_view` con Markdown y CSV, alias `toggle_csv_view` y binding `Toggle View` (D2)
- [ ] 2.3 `preview_status` y `_refresh_status`; avisos en `_search_target` y `action_go_to_line` (D3)
- [ ] 2.4 Tests (`tests/test_markdown_preview.py`):
  - alternar y renderizar texto no guardado;
  - volver con el cursor y el foco;
  - texto plano sin cambios;
  - cada pestaña recuerda su modo;
  - guardar en la vista previa;
  - avisos de `Ctrl+F` / `Ctrl+R` / `Ctrl+G`;
  - barra de estado;
  - `open_links=False`.

## 3. Documentación

- [ ] 3.1 README, AGENTS.md y el punto 5 de §10 del análisis

## 4. Verificación

- [ ] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate markdown-preview --strict`
- [ ] 4.2 Recorridos guionizados sin regresiones
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
