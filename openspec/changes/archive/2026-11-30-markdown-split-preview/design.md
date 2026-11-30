# Design

## Context

- `EditorTabPane` contiene el editor y, en la vista previa completa, un `MarkdownPreview` montado detrás mientras el editor está oculto (`display = False`). `pane.previewing` indica que la vista previa ocupa la pestaña, y la app la usa para bloquear la búsqueda y para la barra de estado.
- `MarkdownPreview(VerticalScroll)` envuelve un `Markdown`; `Markdown.update(text)` vuelve a renderizar.
- La app ya recibe `TextArea.SelectionChanged` para la barra de estado. `TextArea.Changed` sube hasta la app.

## Decisions

### D1. Estado en el pane
- `EditorTabPane.split: bool`. `previewing` pasa a ser `preview is not None and not split`: con la vista dividida el editor se ve y se puede usar, así que búsqueda, ir a línea y la barra de estado funcionan sin cambios.
- `focus_content()` enfoca el editor cuando hay vista dividida.

### D2. Maquetación
- Con la vista dividida, el pane lleva la clase `-split`. El CSS de la app le da `layout: horizontal`, y al editor y a la vista previa `width: 1fr`.
- La vista previa dividida lleva un borde izquierdo (`border-left: tall $panel`).
- Al quitarla, se desmonta la vista previa y se quita la clase.

### D3. Alternar
`action_toggle_split_preview`:

1. Si la pestaña activa no es un `EditorTextArea` Markdown, no hace nada.
2. Si la vista dividida está activa: desmonta la vista previa, `split = False`, quita `-split` y enfoca el editor.
3. Si la vista previa completa está activa: la reutiliza, pone `split = True` y `-split`, muestra el editor y lo enfoca.
4. Si no: monta un `MarkdownPreview(editor.text)` y hace lo mismo que en el paso 3.

`Ctrl+,` (`_toggle_markdown_preview`) con la vista dividida activa la quita, igual que el paso 2.

### D4. En directo
`on_text_area_changed`: si el editor está en un pane con vista dividida, (re)programa `set_timer(0.3, ...)`, uno por pane (`pane.split_timer`, que se cancela al reprogramar). Al vencer, `preview.update_text(editor.text)`, que llama a `Markdown.update`.

### D5. Seguir al cursor
`on_text_area_selection_changed`: con la vista dividida, `preview.scroll_to_fraction(row / max(1, line_count - 1))`, que hace `scroll_to(y=fraction * max_scroll_y, animate=False)`.

### D6. Atajo
`Binding("alt+p", "toggle_split_preview", "Split Preview", show=False)` recibe el id `toggle_split_preview`. Comando de paleta "toggle split preview". `KeyEnum.ALT_P`.

## Risks / Trade-offs

- **Renderizar documentos largos** en cada pausa puede costar. La pausa de 0,3 s lo limita a cuando se deja de teclear.
- **La sincronía proporcional** no es exacta: los bloques renderizados no miden lo mismo que las líneas de texto. Para notas basta.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
