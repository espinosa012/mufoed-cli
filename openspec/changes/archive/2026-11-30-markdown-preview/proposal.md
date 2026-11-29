# Proposal

## Why

El editor es un "cuaderno" centrado en Markdown, pero no hay forma de ver el documento renderizado (`notes/analisis-2026-11-27.md` §10, punto 5). Es el siguiente change de la fase 4.

## What Changes

- **`Ctrl+,` en una pestaña Markdown** alterna entre el texto y una vista previa renderizada de solo lectura, igual que alterna entre tabla y texto en un CSV.
  - La vista previa muestra el texto actual, aunque no esté guardado.
  - Se desplaza con el teclado y el ratón.
  - Al volver, el cursor del editor está donde estaba.
- Mientras se ve la vista previa:
  - la barra de estado muestra `Preview | Markdown`;
  - guardar, cerrar y el estado de "sin guardar" funcionan igual que en el texto;
  - `Ctrl+F`, `Ctrl+R` y `Ctrl+G` avisan de que hay que volver al texto (`Ctrl+,`).
- Cada pestaña recuerda su modo, así que cambiar de pestaña y volver mantiene la vista previa.
- `Ctrl+,` en un fichero que no es CSV ni Markdown no hace nada.
- El atajo del pie pasa de `Toggle CSV View` a `Toggle View`.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Reutilizar `Ctrl+,`** en lugar de añadir un atajo nuevo.
- **Usar el `Markdown` de Textual con `open_links=False`, dentro de un contenedor desplazable propio**, en lugar de `MarkdownViewer`, que navega al pulsar un enlace aunque se le diga que no. Pulsar un enlace no abre el navegador ni navega a otros ficheros.
- **Alternar en la misma pestaña, sin pantalla dividida.**

### Fuera de alcance

- Vista dividida (texto y vista previa a la vez) con actualización en directo.
- Navegar por los enlaces.
- Imágenes.

## Capabilities

### New Capabilities

- `markdown-preview`: vista previa renderizada de los ficheros Markdown.

### Modified Capabilities

- `status-bar`: se añade "Estado de la vista previa".

## Impact

- **Código**:
  - `src/vg_notebook/ui/widgets/markdown_preview.py` (nuevo) y `editor_tab_pane.py`: la vista previa de la pestaña;
  - `src/vg_notebook/managers/tab_manager.py`: enfoca lo que muestra la pestaña;
  - `src/vg_notebook/app.py`: `action_toggle_view` y avisos en buscar e ir a línea;
  - `src/vg_notebook/ui/status.py`.
- **Tests**: un fichero nuevo, `tests/test_markdown_preview.py`.
