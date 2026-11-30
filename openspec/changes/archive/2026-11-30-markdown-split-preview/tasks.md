# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Hoy no hay vista dividida.

## 2. Implementación

- [x] 2.1 `EditorTabPane.split`, `previewing` y `focus_content` (D1)
- [x] 2.2 CSS `-split` y `MarkdownPreview.update_text` / `scroll_to_fraction` (D2)
- [x] 2.3 `action_toggle_split_preview` y `Ctrl+,` con la vista dividida (D3)
- [x] 2.4 Refresco con pausa (D4) y seguimiento del cursor (D5)
- [x] 2.5 Binding `alt+p`, comando de paleta y `KeyEnum.ALT_P` (D6)

## 3. Tests

- [x] 3.1 `tests/test_markdown_split.py`:
  - alternar;
  - en directo;
  - foco y búsqueda;
  - paso desde y hacia la vista previa completa;
  - ficheros que no son Markdown;
  - desplazamiento;
  - guardar.

## 4. Documentación

- [x] 4.1 README (atajo e id), AGENTS.md y el punto 5 de §10 del análisis

## 5. Verificación

- [x] 5.1 Puerta completa en verde y `openspec validate markdown-split-preview --strict`
- [x] 5.2 Sondeo visual en la app
