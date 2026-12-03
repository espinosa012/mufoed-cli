# Design

## Context

`MarkdownPreview` (`ui/widgets/markdown_preview.py`) es un `VerticalScroll` con un `Markdown` de Textual dentro. Ese widget crea un hijo por bloque (`MarkdownH1`, `MarkdownParagraph`, `MarkdownBulletList` → `MarkdownListItem` → …). Con `AGENTS.md` son 511 widgets.

Medido con cProfile al pulsar `Ctrl+T` en la app real (headless, 200×55):

- maquetación (`_refresh_layout` / `arrange` / `get_content_height`): ~0,7 s;
- aplicar CSS a cada widget nuevo (`stylesheet.apply`): ~0,4 s;
- el foco en la vista previa reestiliza todos los descendientes por `:focus-within` (`watch_has_focus`): ~0,2 s;
- montar y componer (`mount_all`, `_compose`): ~0,2 s.

Un prototipo con `Static(rich.markdown.Markdown(text, hyperlinks=False))` dentro del mismo `VerticalScroll` tarda ~0,1 s en montarse y pintarse, y ~0,07 s en actualizarse.

La app usa `MarkdownPreview(text)`, `.update_text(text)`, `.scroll_to_fraction(f)`, `.text`, y la monta, oculta y quita igual que ahora. Ver proposal.md para la motivación.

## Goals / Non-Goals

**Goals:**

- Que el número de widgets de la vista previa sea constante (contenedor + un hijo).
- Mantener la API pública de `MarkdownPreview` para que `app.py` no cambie.

**Non-Goals:**

- Igualar el aspecto exacto del widget de Textual.
- Estilos a partir de la paleta del tema.

## Decisions

- **`Static` con `rich.markdown.Markdown`.** Rich ya convierte Markdown a texto con estilo, con listas anidadas, citas, tablas, reglas y código con Pygments. Textual pinta cualquier renderable de Rich y cachea las líneas por ancho, así que el desplazamiento no vuelve a renderizar.
  - *Alternativa descartada: renderizar con `markdown-it` a `Content` de Textual a mano.* Daría estilos del tema, pero es reimplementar Rich (listas, tablas, código) con más riesgo.
  - *Alternativa descartada: mantener el widget de Textual y reutilizarlo oculto entre toggles.* La primera apertura seguiría tardando lo mismo y cada refresco de la vista dividida rehace los bloques.
- **`hyperlinks=False`.** Los enlaces se ven como `texto (url)` sin estilo `link`, así que Textual no los hace clicables y no se puede abrir el navegador. Sustituye la protección actual (no usar `MarkdownViewer`).
- **`update_text` llama a `Static.update` con un `Markdown` nuevo**, y sigue sin hacer nada si el texto no cambió. `document` devuelve el `Static` (antes el `Markdown`), y `rendered_text()` (nuevo, para tests y depuración) devuelve el texto plano tal como se ve al ancho actual.
- **`code_theme`**: el de Rich por defecto (`monokai`), que encaja con los temas oscuros incluidos.

## Risks / Trade-offs

- [El aspecto cambia: H1 centrado, sin los colores del tema] → Se documenta en la propuesta; colorear con la paleta queda como cambio posterior.
- [Un Markdown enorme (cientos de KB) todavía tarda en convertirse en un solo paso en el hilo de la UI] → El coste es lineal y bajo (~3 ms/KB medido); fuera de alcance moverlo a un hilo.
- [Los tests consultaban widgets de Textual (`MarkdownH1`, `Markdown.source`, `LinkClicked`)] → Se reescriben contra `rendered_text()` y `text`.
