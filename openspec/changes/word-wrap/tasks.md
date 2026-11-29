# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy `Alt+Z` no hace nada y todo se ajusta, también el código y la vista de texto del CSV.

## 2. Implementación

- [x] 2.1 `LanguageSupport.soft_wrap` (markdown, texto plano) y el valor por defecto en `EditorTextArea`; `CsvRawEditor` sin ajuste (D1, D2)
- [x] 2.2 Binding `alt+z` y `action_toggle_word_wrap` en `KeyboardTextArea` con aviso; `KeyEnum.ALT_Z` (D2)
- [x] 2.3 Acción de la app y comando "toggle word wrap" (D3)
- [x] 2.4 Tests (`tests/test_word_wrap.py`):
  - valores por defecto por lenguaje;
  - `Alt+Z` en el editor y en la vista de texto del CSV;
  - el texto no cambia;
  - la línea larga se ve en varias filas;
  - comando de la paleta;
  - sin efecto en la tabla CSV.

## 3. Documentación

- [x] 3.1 README, AGENTS.md y el punto 9 de §10 del análisis

## 4. Verificación

- [x] 4.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate word-wrap --strict`
- [x] 4.2 Recorridos guionizados sin regresiones
- [ ] 4.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
