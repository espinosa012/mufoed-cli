# Tasks

## 1. Vista previa de un solo widget

- [x] 1.1 Reescribir `MarkdownPreview` con un `Static` que renderiza `rich.markdown.Markdown(text, hyperlinks=False)`; mantener `text`, `document`, `update_text` (no-op si no cambia) y `scroll_to_fraction`, y añadir `rendered_text()`. Verificar: `uv run pytest tests/test_markdown_preview.py tests/test_markdown_split.py` tras 1.2.
- [x] 1.2 Adaptar `tests/test_markdown_preview.py` y `tests/test_markdown_split.py` para que comprueben el texto renderizado (`rendered_text()`, `text`) en lugar de los widgets de Textual (`Markdown`, `MarkdownH1`, `LinkClicked`); el test de enlaces hace clic en el enlace y comprueba `x (https://example.com)` y que `open_url` no se llama. Verificar: los dos ficheros pasan.
- [x] 1.3 Test nuevo: con un `.md` de 1000 ítems de lista, `Ctrl+T` muestra la vista previa en menos de 1 s, la vista previa tiene un número constante de widgets, y `Alt+P` abre la vista dividida y la refresca tras la pausa en menos de 1 s. Verificar: pasa, y falla con la implementación anterior (comprobado con `git stash`).
- [x] 1.4 Actualizar la sección "Markdown preview" de `AGENTS.md` (un solo `Static` con Rich, por qué no el widget `Markdown` de Textual). Verificar: leer la sección.

## 2. Verificación

- [x] 2.1 Medir con el script de benchmark la apertura de la vista previa de `AGENTS.md` en la app (antes ~0,7–1,5 s) y anotar el resultado. Verificar: < 0,3 s.
- [x] 2.2 `uv run ruff check`, `uv run ruff format --check`, `uv run pyright` (0 errores) y `uv run pytest` pasan.

## Workflow follow-up

- Archivar el cambio (`/opsx:archive`) sincronizando el delta en `openspec/specs/markdown-preview/spec.md`.
- Commit local en `perf/markdown-preview-speed`; no hacer push sin permiso.
