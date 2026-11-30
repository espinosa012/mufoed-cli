# Proposal

## Why

`markdown-preview` resolvió la vista previa como alternancia (`Ctrl+,`): se ve el texto o el resultado, nunca los dos a la vez. El análisis (`notes/analisis-2026-11-27.md` §10, punto 5) dejó pendiente el *split* en directo, que es lo más cómodo al escribir: editar a la izquierda y ver el resultado a la derecha mientras se teclea.

## What Changes

- **Vista dividida.** En una pestaña Markdown, `Alt+P` (y el comando "toggle split preview" de la paleta) parte la pestaña en dos columnas: el editor a la izquierda y la vista previa renderizada a la derecha. Otra pulsación la quita.
- **En directo.** La vista previa se actualiza sola mientras se escribe, con una pausa de 0,3 s para no renderizar en cada tecla. Usa el texto actual, aunque no esté guardado.
- **Sigue al cursor.** Al mover el cursor, la vista previa se desplaza a la misma altura proporcional del documento.
- **Todo sigue funcionando en el editor.** El foco se queda en el editor, así que guardar, buscar, reemplazar, ir a línea, deshacer y el ajuste de línea funcionan como siempre, y la barra de estado muestra la posición del cursor.
- **Con la vista previa completa.** `Alt+P` desde la vista previa completa pasa a la dividida, y `Ctrl+,` desde la dividida vuelve al texto solo.
- En pestañas que no son Markdown, `Alt+P` no hace nada.
- El atajo se puede reasignar en `config.json` con el id `toggle_split_preview`.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **`Alt+P`**, en la línea de `Alt+Z`. `Ctrl+Shift+,` solo llega en terminales con el protocolo de teclado de kitty.
- **Columnas al 50 %**, sin redimensionado.
- **Sincronizar el desplazamiento de forma proporcional** al cursor y no por bloques, que es sencillo y suficiente para notas.

### Fuera de alcance

- Redimensionar las columnas o ponerlas una encima de otra.
- Desplazar el editor al mover la vista previa.
- Recordar la vista dividida en la sesión.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `markdown-preview`: añade la vista dividida en directo.

## Impact

- **Código**:
  - `EditorTabPane.split` y la clase CSS `-split`;
  - `MarkdownPreview.update_text` y `scroll_to_fraction`;
  - `app.py`: binding `alt+p`, `action_toggle_split_preview`, refresco con pausa en `on_text_area_changed` y desplazamiento en `on_text_area_selection_changed`;
  - comando de paleta "toggle split preview".
- **Tests**: `tests/test_markdown_split.py`. Hay que actualizar el número de bindings en `test_main.py` y la lista de comandos de la paleta.
