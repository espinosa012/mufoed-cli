# Design

## Context

- `TextArea.soft_wrap` (Textual 8) es un reactivo que ajusta las líneas visualmente sin tocar el documento.
- `EditorTextArea` y `CsvRawEditor` heredan de `KeyboardTextArea` (`editing/text_keys.py`).
- `LanguageSupport` es la única fuente de los datos de cada lenguaje.
- Los widgets pueden usar `self.app.notify`, que es API de Textual.

## Decisions

### D1. `LanguageSupport.soft_wrap: bool = False`
Vale `True` en `markdown` y en `PLAIN_TEXT`. `EditorTextArea.__init__` fija `self.soft_wrap = support_for_language(language).soft_wrap` después de aplicar el lenguaje. Cambiar el lenguaje más tarde, al guardar con otro nombre, no toca el ajuste que el usuario eligió.

### D2. Binding común
`KeyboardTextArea` añade:

- `Binding("alt+z", "toggle_word_wrap", priority=True)`;
- `action_toggle_word_wrap()`, que invierte `soft_wrap` y avisa.

`CsvRawEditor` lo hereda y mantiene `soft_wrap = False` por defecto. `TextArea` arranca con `soft_wrap=True`, así que `CsvRawEditor` lo fija a `False` explícitamente.

### D3. App y paleta
- `VgNotebookApp.action_toggle_word_wrap` aplica la acción al `TextArea` visible de la pestaña activa: el editor, o la vista de texto del CSV. En la tabla CSV o en la vista previa de Markdown no hace nada.
- `EditorCommandProvider` añade "toggle word wrap" → `toggle_word_wrap`.

## Risks / Trade-offs

- **Cambia lo que se ve por defecto en Markdown y texto plano**, que hoy no se ajustan. Es lo que pide el análisis para prosa, y `Alt+Z` lo deshace.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
