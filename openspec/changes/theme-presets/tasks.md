# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde antes de tocar nada (`uv run ruff check`, `uv run ruff format --check`, `uv run pyright` con 0 errores, `uv run pytest`), comprobando los códigos de salida. Guion: hoy solo existe `theme/theme.json` (Dracula) y `{"base": "harbor"}` no tiene efecto.

## 2. Temas incluidos y `base`

- [x] 2.1 `git mv theme/theme.json theme/themes/dracula.json`; `package-data` con `theme/themes/*.json`; `THEMES_DIR`, `DEFAULT_THEME_NAME`, `available_themes()` y `theme_file()` (D1). Verificar que `test_package.py` comprueba la nueva ruta y está en verde, y que `tests/test_theme_palette.py` sigue en verde sin cambios de valores.
- [x] 2.2 `theme/themes/harbor.json`: tokens de `dracula.json`, `palette` y `ui` de la propuesta (D1). Tests en `tests/test_theme_presets.py`: escenarios "Paleta de harbor" y "Temas completos" (14 colores `#rrggbb`, todos los tokens resuelven y ningún hex fuera de `palette` en cada tema).
- [x] 2.3 `base` en `ThemeLoader` (`base_name`, ruta del tema elegido, `base` como clave meta) (D2). Tests: escenarios "Elegir harbor" (editor montado en una `App` vacía y `build_app_theme()`), "Base y paleta del usuario", "Tema desconocido", `base` que no es cadena, y `theme_path` explícito que ignora `base`.

## 3. Comando "select theme"

- [x] 3.1 `ThemeSelected`, `ThemeSelectProvider`, `theme_select_provider`, comando "select theme", `action_select_theme` y `on_theme_selected` (D3). Tests en `tests/test_theme_presets.py`:
  - escenarios "Sin tema de usuario", "Conservar el resto", "Paleta propia" y "Fichero inválido";
  - recorrido real con la paleta de comandos: `ctrl+p` → "select theme" → `harbor` → `theme.json` con `base` `harbor`;
  - la lista marca el tema actual.

  Actualizar la lista de comandos de `tests/test_find_replace.py`.

## 4. Documentación

- [x] 4.1 README (sección Theme: temas incluidos, `base`, "select theme", el aviso sobre `palette` propia y la tabla de colores de `harbor`), AGENTS.md (Theme system y lista de tests) y §4.7 del análisis. Verificar con `grep -rn "theme/theme.json" README.md AGENTS.md src tests` que no quedan rutas antiguas.

## 5. Verificación

- [x] 5.1 Puerta completa en verde comprobando códigos de salida, y `openspec validate theme-presets --strict`.
- [x] 5.2 Recorrido guionizado con la app real:
  - sin `theme.json`, la app se ve igual que antes (captura idéntica a la de `main`);
  - con `{"base": "harbor"}`, se ve la paleta de `harbor` (captura).
- [ ] 5.3 Clon limpio: `uv sync --locked`, puerta completa y `uv run pre-commit run --all-files` (el tema se empaqueta: `uv build` y el wheel contiene `vg_notebook/theme/themes/harbor.json`).

## Workflow follow-up

- Archivar el cambio con `/opsx:archive` cuando esté implementado y verificado.
