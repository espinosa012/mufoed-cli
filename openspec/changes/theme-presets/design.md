# Design

## Context

- Después de `theme-palette`, `ThemeLoader` fusiona tres capas: `DEFAULT_THEME`, el `theme.json` del paquete (`theme_path`, por defecto `theme/theme.json`) y el `./theme.json` del usuario (`user_theme_path`). `palette()` y `ui_colors()` leen sus secciones de las mismas capas.
- Los widgets construyen el tema por su cuenta: `EditorTextArea`, `CsvEditor` y `AsciiDirectoryTree` llaman a `ThemeLoader()` sin argumentos, y la app llama a `build_app_theme()` en `__init__`. Ninguno tiene acceso a `config.json`.
- Las listas de la paleta de comandos (open recent, git changes, git file history) usan providers ligados con `type()` que publican un mensaje que la app atiende.
- `pyproject.toml` empaqueta solo `theme/theme.json`; `test_package.py` comprueba esa ruta.

## Goals / Non-Goals

**Goals:**
- Tener `dracula` y `harbor` en el repositorio como temas completos y poder elegir uno sin escribir colores a mano.
- Sin cambios para quien no tiene `base`: sigue viendo `dracula`.

**Non-Goals:**
- Ver proposal.md, Fuera de alcance.

## Decisions

### D1. Temas en `theme/themes/`
`theme/theme.json` se mueve con `git mv` a `theme/themes/dracula.json` sin cambios y se añade `theme/themes/harbor.json`. `harbor.json` copia los tokens de `dracula.json` (son todos referencias) con su propia `palette` y su propia `ui` (`primary` → `$orange`, `secondary` → `$panel`, `accent` → `$pink`; el resto, igual que `DEFAULT_UI`). `package-data` pasa a `theme/themes/*.json`.

`loader.py` añade:

- `THEMES_DIR = Path(__file__).parent / "themes"` y `DEFAULT_THEME_NAME = "dracula"`;
- `available_themes() -> list[str]`, que devuelve los nombres de los `.json` de `THEMES_DIR`, ordenados;
- `theme_file(name) -> Path`.

*Alternativa descartada:* que `harbor` defina solo `palette` y `ui` y herede los tokens de `DEFAULT_THEME`. Los tokens de `DEFAULT_THEME` y los de `dracula.json` difieren en algún detalle (`common.boolean`), y el tema quedaría incompleto como ejemplo.

### D2. `base` en el `theme.json` del usuario
En `ThemeLoader.__init__`, `user_theme_path` se resuelve antes que `theme_path`. Sin un `theme_path` explícito:

1. Lee la capa del usuario con `_read_layer`.
2. Si `raw.get("base")` es una cadena incluida en `available_themes()`, usa ese tema; si no, `dracula`.
3. `theme_path = theme_file(nombre)`.

`base_name` queda como atributo público. Con un `theme_path` explícito (tests y shim), `base` se ignora, como hasta ahora se ignoraba el fichero del paquete. `_entries()` y el formato plano ignoran `base`: se añade a `THEME_META_SECTIONS`, que pasa a ser `("palette", "ui", "base")`, así que nunca se trata como token. `_default_theme_path()` devuelve `theme_file("dracula")`, de modo que los tests que la usan siguen apuntando al tema por defecto.

*Alternativa descartada:* `config.json` `theme`. Habría que pasar la configuración a todos los widgets que construyen el tema, y hoy no acceden a la app.

### D3. "select theme"
- `ui/commands.py`:
  - `ThemeSelected(name)` (mensaje);
  - `ThemeSelectProvider`, con `themes` y `current`;
  - `theme_select_provider(themes, current)`, con el patrón de `recent_files_provider`.

  `discover`/`search` muestran `harbor` y `dracula (current)`.
- `EditorCommandProvider.COMMANDS` añade `("select theme", "select_theme", "Choose a bundled colour theme")` tras "edit theme".
- `VgNotebookApp.action_select_theme()` abre `CommandPalette(providers=[theme_select_provider(available_themes(), loader.base_name)], placeholder="Theme…")`.
- `on_theme_selected(message)`:
  1. Lee `path = loader.user_theme_path`. Si existe, lo parsea con `json.loads`; si falla o no es un objeto, muestra `Could not update theme.json: not a JSON object` con `severity="error"` y no hace nada más.
  2. Pone `data["base"] = name`, conservando el orden del resto de claves (`base` queda al principio si es nueva), y escribe `json.dumps(data, indent=4, ensure_ascii=False) + "\n"` con `atomic_write_text`. Un `OSError` muestra un error.
  3. Avisa con `Theme <name> applies after restarting`. Si `data` tiene una `palette` no vacía, avisa también con `theme.json has its own palette: its colours override <name>'s` (`severity="warning"`).
  4. Si `path` es nuevo, refresca el explorador. Si está abierto en una pestaña, la detección de cambios en disco ya lo recarga o pregunta.

*Alternativa descartada:* borrar la `palette` del usuario al cambiar de tema. Perdería cambios del usuario sin avisar; es mejor avisar.

## Risks / Trade-offs

- [El `./theme.json` que crea "edit theme" copia los 14 colores, así que tapa la paleta de un tema que se elija después] → "select theme" lo avisa (D3, paso 3). README lo explica: para cambiar de tema, quitar o recortar `palette`.
- [Reescribir `theme.json` pierde su formato] → solo cambia la sangría (JSON no admite comentarios). Se conserva el orden de las claves.
- [Mover `theme/theme.json` rompe rutas] → solo lo usan `ThemeLoader._default_theme_path`, `test_package.py`, README y AGENTS.md, y todos se actualizan.

## Migration Plan

No hace falta migrar nada. Para volver atrás, se revierte el commit: `base` se ignoraría, porque las secciones desconocidas no se tratan como tokens en el formato por ámbitos.
