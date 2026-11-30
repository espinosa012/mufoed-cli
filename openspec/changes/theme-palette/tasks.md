# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde antes de tocar nada (`uv run ruff check`, `uv run ruff format --check`, `uv run pyright` con 0 errores, `uv run pytest`), comprobando los códigos de salida. Guion: hoy cambiar un hex obliga a editar varios tokens, el fondo del editor no se puede cambiar y `app.theme == "dracula"`.

## 2. Paleta, referencias y colores base

- [ ] 2.1 `theme/defaults.py`: `DEFAULT_PALETTE` (14 colores), `DEFAULT_UI`, `THEME_META_SECTIONS`; `DEFAULT_THEME` con referencias `$nombre`; quitar `BASE_COLORS` (D1, D3). Verificar con un test que cada referencia de `DEFAULT_THEME` resuelve al mismo hex que tenía antes del cambio.
- [ ] 2.2 `theme/parser.py`: `StyleParser.parse` / `try_parse` con `palette=` y `resolve_color(value, palette)`; nombre desconocido → `ColorParseError` / `None` (D2). Tests: `bold $background on $yellow`, referencia desconocida, `$x` sin paleta sigue siendo inválido.
- [ ] 2.3 `theme/loader.py`: `palette()` (capas, solo `#rrggbb`, minúsculas), `load_scoped()` resolviendo con la paleta final, claves meta ignoradas en `_entries` y en el formato plano, `_is_scoped_format` con `palette` / `ui` (D1). Tests en `tests/test_theme_palette.py`: escenarios "Valores por defecto", "Cambiar un color", "Color nuevo", "La capa del usuario cambia el tema del paquete", "Colores de columna con referencias", "Hex mal escrito", "Referencia desconocida" y una sección `palette` que no es un objeto.
- [ ] 2.4 `theme/theme.json` del paquete: sección `palette` y todos los colores como referencias, con los mismos valores resueltos que hoy (D3). Verificar con un test que los estilos resueltos de cada ámbito son idénticos a los de antes del cambio (se toman como referencia los hex actuales). Además, `test_package.py` sigue en verde.
- [ ] 2.5 `theme/builder.py`: `build_text_area_theme` con colores base de la paleta (D4); `load_csv_theme` con los valores por defecto resueltos. Test: escenario "Fondo del editor" (`base_style.bgcolor` y el fondo de un `EditorTextArea` montado en una `App` vacía).
- [ ] 2.6 Adaptar `tests/test_scoped_themes.py` y `tests/test_theme_manager.py`, que comparan con hex literales de `DEFAULT_THEME`, mediante un helper que resuelve con `DEFAULT_PALETTE`. `uv run pytest tests/test_scoped_themes.py tests/test_theme_manager.py` en verde.

## 3. Tema de la interfaz

- [ ] 3.1 `build_app_theme()` con la sección `ui` por capas, validación de papeles y `variables` (D5). Tests: igualdad campo a campo con `BUILTIN_THEMES["dracula"]` (sin distinguir mayúsculas, incluidos `dark`, `luminosity_spread`, `text_alpha` y `variables`), y los escenarios "Acento propio" y "Papel inválido".
- [ ] 3.2 `VgNotebookApp.__init__`: `register_theme(build_app_theme())` y `theme = "vg-notebook"` (D5). Sustituir `test_app_uses_dracula_theme` por los escenarios "Arranque" (`app.theme == "vg-notebook"`, `primary` `#bd93f9`) y "Fondo de la interfaz" (`app.current_theme.background == "#101010"` con un `theme.json` en `tmp_path`).

## 4. Explorador

- [ ] 4.1 `load_explorer_styles()` y su uso en `AsciiDirectoryTree`; eliminar `GIT_STYLES` y `MATCH_STYLE` (D6). Tests: escenario "Marca de modificado" (estilo de la marca `M` en una `App` vacía con `set_git_status`) y resaltado del filtro en `bold` con el `yellow` de la paleta. `tests/test_sidebar_filter.py` y `tests/test_git_status.py` siguen en verde.

## 5. Comando "edit theme"

- [ ] 5.1 Comando "edit theme" en `EditorCommandProvider.COMMANDS` y `action_edit_theme` (D7). Tests en `tests/test_theme_palette.py`:
  - "Sin tema de usuario": se crea `theme.json` con `palette` y 14 colores, la pestaña se abre y aparece el aviso;
  - "Tema de usuario existente": el contenido queda igual byte a byte;
  - error de escritura: avisa y no abre pestaña.

  Actualizar la lista de comandos esperada en `tests/test_find_replace.py`.

## 6. Documentación

- [ ] 6.1 README (sección Theme: `palette`, `$nombre`, `ui`, "edit theme", reinicio necesario, con un ejemplo de cambiar un hex), AGENTS.md (Theme system: paleta, `vg-notebook` en lugar de `dracula`, explorador; lista de tests con `test_theme_palette.py`) y §4.7 del análisis (la interfaz ya no está fija en `dracula`). Verificar con `grep -n dracula README.md AGENTS.md` que solo quedan menciones como origen de los valores por defecto.

## 7. Verificación

- [ ] 7.1 Puerta completa en verde comprobando códigos de salida (`uv run ruff check`, `uv run ruff format --check`, `uv run pyright` 0 errores, `uv run pytest`) y `openspec validate theme-palette --strict`.
- [ ] 7.2 Recorrido guionizado con `uv run vg-notebook`:
  - sin `theme.json` de usuario, la app se ve igual que antes;
  - "edit theme", cambiar `pink` y `background`, reiniciar: cambian los h1 de Markdown, el fondo del editor y el de la interfaz.
- [ ] 7.3 Clon limpio: `uv sync --locked`, puerta completa y `uv run pre-commit run --all-files`.

## Workflow follow-up

- Archivar el cambio con `/opsx:archive` cuando esté implementado y verificado (sincroniza los deltas de `theming` y `file-explorer`).
