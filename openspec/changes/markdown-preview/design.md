# Design

## Context

- Cada pestaña es un `EditorTabPane` con `editor`, que es el `EditorTextArea` o el `CsvEditor` (`EditableDocument`). Guardar, cerrar y el estado de "sin guardar" usan `tab_manager.get_current_content()`, que devuelve ese editor.
- `Ctrl+,` es una binding de la app (`toggle_csv_view`) y también de `CsvEditor` (`toggle_view`).
- `MarkdownViewer` de Textual 8 navega al pulsar un enlace aunque tenga `open_links=False`: su `_on_markdown_link_clicked` llama a `go(href)`, que intenta cargar el enlace como fichero. Lo comprobó un test durante la implementación. `Markdown(text, open_links=False)` solo, en cambio, no hace nada con los enlaces.
- La barra de estado se refresca con `_refresh_status()`, también al recibir el foco un widget de la pestaña activa (`DescendantFocus`).

## Goals / Non-Goals

**Goals**
- Alternar texto y vista previa por pestaña sin tocar el documento.

**Non-Goals**
- Vista dividida en directo, navegar por enlaces e imágenes.

## Decisions

### D1. La vista previa vive en el `EditorTabPane`
`EditorTabPane` gana:

- `preview: MarkdownPreview | None`, un `VerticalScroll` enfocable con un `Markdown(text, open_links=False)`, en `ui/widgets/markdown_preview.py`;
- `previewing`, una propiedad.

- `focus_content()`, que enfoca la vista previa o el editor. Lo usan la activación de pestañas y `TabManager` en lugar de `editor.focus()`.

El editor no se sustituye: sigue montado, oculto con `display = False`. Así `get_current_content()` sigue devolviendo el documento, y guardar, cerrar y el estado de "sin guardar" no cambian.

### D2. `VgNotebookApp.action_toggle_view` (`Ctrl+,`)
- **`CsvEditor`**: `editor.action_toggle_view()`, como hasta ahora.
- **`EditorTextArea` con lenguaje `markdown`**:
  - si no está en vista previa: monta `MarkdownPreview(editor.text)` en la pestaña, oculta el editor y la enfoca tras el refresco;
  - si ya lo está: elimina el visor, muestra el editor y lo enfoca. El cursor no se toca.
- **Otro caso**: no hace nada.

La binding de la app pasa a ser `toggle_view` / `Toggle View`. Se mantiene `action_toggle_csv_view` como alias para no romper la paleta ni los tests.

### D3. Estado y avisos
- `_refresh_status()`: si la pestaña activa está en vista previa, escribe `preview_status("Markdown")`, que es `Preview | Markdown`, una función nueva en `ui/status.py`. Si no, lo de siempre.
- `_search_target()` y `action_go_to_line()`: si la pestaña activa está en vista previa, avisan con `Switch to the text view (Ctrl+,) to search` (o `… to go to a line`) y no hacen nada más.

## Risks / Trade-offs

- **La vista previa es una instantánea** del texto en el momento de abrirla. Para verla actualizada hay que volver al texto y abrirla otra vez. La vista en directo queda para un change posterior.
- **Renderizar un Markdown muy grande** puede tardar. Es la misma cuesta que con el `Markdown` de Textual, y se acepta.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
