# Proposal

## Why

El usuario informó (2026-12-03) de que `Ctrl+T` en un Markdown pequeño (`AGENTS.md`, 30 KB) tarda unos segundos en mostrar la vista previa. Medido con `run_test` (200×55): abrirla cuesta 0,7–1,5 s y cerrarla 0,3 s, y en un terminal real (pintado, ventana más grande) llega a varios segundos.

La causa es el widget `Markdown` de Textual: crea un widget por bloque, ítem de lista y celda. `AGENTS.md` genera unos 500 widgets que hay que montar, estilar (CSS) y maquetar uno a uno. Además, al dar el foco a la vista previa, `:focus-within` vuelve a aplicar estilos a todos ellos (0,2 s). El coste crece con el número de bloques, no con los bytes, así que cualquier fichero con muchas listas lo sufre. La vista dividida (`Alt+P`) paga ese mismo coste al abrirse y otra vez en cada refresco tras escribir.

El análisis de partida (`notes/analisis-2026-11-27.md` §10.5) proponía la vista previa con `MarkdownViewer` de Textual y no midió su coste; este hallazgo es nuevo.

## What Changes

- **La vista previa se renderiza como un único widget**: el Markdown se convierte en texto con estilo de una sola vez (`rich.markdown.Markdown`) en lugar de montar un widget por bloque. Abrir la vista previa de `AGENTS.md` baja de ~0,7–1,5 s a ~0,1 s, y refrescar la vista dividida a ~0,07 s.
- **Aspecto**: cambia ligeramente. Los títulos, listas, citas, tablas y bloques de código se siguen viendo renderizados, pero con el estilo de Rich (por ejemplo, el título de nivel 1 centrado, el código con resaltado de Pygments). Los enlaces se muestran como `texto (url)` y no son clicables, así que siguen sin abrir el navegador.
- Comportamiento sin cambios: atajos, foco, desplazamiento, vista dividida con refresco y seguimiento del cursor, acciones bloqueadas durante la vista previa.

### Decisiones tomadas sin preguntar

- **Rich en lugar de optimizar el widget de Textual.** Con cientos de widgets no hay ajuste que lo haga instantáneo (montar, estilar y maquetar cada uno es el coste). Rich ya es dependencia de Textual, así que no se añade nada.
- **Enlaces no clicables** (`hyperlinks=False`): la URL se ve junto al texto. Es más simple y cumple el requisito de no abrir el navegador.

### Fuera de alcance

- Colorear la vista previa con la paleta del tema (`theme.json`): usa los estilos por defecto de Rich. Puede ser un cambio posterior.
- Renderizado incremental o en segundo plano para ficheros Markdown enormes (cientos de KB): con un solo widget, el coste que queda es lineal y pequeño.
- La vista previa de otros formatos.

## Capabilities

### New Capabilities

(ninguna)

### Modified Capabilities

- `markdown-preview`: "Alternar la vista previa" y "Vista previa dividida en directo" añaden un requisito de rapidez: la vista previa es un único widget cuyo coste no depende del número de bloques, y los enlaces se muestran con su URL.

## Impact

- **Código**: `ui/widgets/markdown_preview.py` (`MarkdownPreview` con un `Static` y `rich.markdown.Markdown`; `document`, `text`, `update_text` y `scroll_to_fraction` se mantienen). `app.py` no cambia.
- **Tests**: `tests/test_markdown_preview.py` y `tests/test_markdown_split.py` dejan de consultar los widgets de Textual (`Markdown`, `MarkdownH1`, `LinkClicked`) y comprueban el texto renderizado; test nuevo de número de widgets constante y de rapidez con un Markdown largo.
- **Docs**: `AGENTS.md` (sección "Markdown preview").
- **Dependencias**: ninguna nueva (`rich` viene con Textual).
