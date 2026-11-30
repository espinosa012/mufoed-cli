# Design

## Context

- `ThemeLoader.load_scoped()` lee tres capas (`DEFAULT_THEME`, `theme.json` del paquete y `./theme.json` del usuario) y las fusiona token a token. Cada valor se parsea en su capa con `StyleParser.try_parse` (o `is_color` para listas), y un valor inválido se descarta, de modo que gana la capa anterior.
- `build_text_area_theme(scope=)` toma los colores base de `BASE_COLORS` (fijos en `defaults.py`) y los estilos de sintaxis de `styles_for(scope)`. `load_csv_theme()` usa `csv_values()`.
- `VgNotebookApp.__init__` fija `self.theme = "dracula"`. El CSS de la app y de los modales usa variables de Textual (`$panel`, `$surface`, `$primary`, `$accent`, `$error`, `$text-muted`), así que basta cambiar el tema de Textual para recolorear la interfaz.
- `AsciiDirectoryTree` usa `GIT_STYLES` y `MATCH_STYLE` con nombres ANSI.
- Los widgets no acceden a la app: cada uno carga el tema por su cuenta (`EditorTextArea` llama a `build_text_area_theme`; `CsvEditor`, a `load_csv_theme`).
- Textual 8.2 expone `textual.theme.Theme`, `App.register_theme` y `BUILTIN_THEMES["dracula"]`: `primary #BD93F9`, `secondary #6272A4`, `warning #FFB86C`, `error #FF5555`, `success #50FA7B`, `accent #FF79C6`, `foreground #F8F8F2`, `background #282A36`, `surface #2B2E3B`, `panel #313442`, `dark=True` y `variables={"button-color-foreground": "#282A36"}`.

## Goals / Non-Goals

**Goals:**
- Un único sitio (`palette`) donde cambiar cada hex, que alcance al editor, al CSV, al explorador y a la interfaz.
- Sin cambios visibles con la configuración por defecto.
- Mantener la tolerancia actual: ningún valor inválido impide arrancar.

**Non-Goals:**
- Caché del tema (se midió en `scoped-themes`: ~0,1 ms por editor).
- Recarga en caliente (ver proposal.md, Fuera de alcance).

## Decisions

### D1. Paleta como capa aparte, resuelta antes que los tokens
`palette` y `ui` son secciones *meta*, no ámbitos de tokens: se añaden a `THEME_META_SECTIONS = ("palette", "ui")` y no a `THEME_SCOPES`.

1. `ThemeLoader.palette()` fusiona `DEFAULT_PALETTE` ← `palette` del paquete ← `palette` del usuario. Solo acepta valores que cumplen `^#[0-9a-fA-F]{6}$` y los guarda en minúsculas.
2. `load_scoped()` parsea después los tokens de todas las capas con esa paleta final.

Así, un `$comment` del tema del paquete usa el `comment` que defina el usuario, que es lo que pide el usuario (cambiar un hex y que cambie todo).

`_entries()` ignora las claves meta en ambos formatos: en el plano, `palette` no debe tratarse como un token. `palette()` y `ui_colors()` leen esas secciones con independencia del formato, así que `_is_scoped_format()` no cambia: una capa con solo `palette` se trata como plana y no aporta tokens.

*Alternativa descartada:* expandir las referencias al leer cada capa. En ese caso, una referencia del paquete quedaría ligada a la paleta del paquete, y cambiar `palette.comment` en el tema del usuario no afectaría a los tokens del paquete.

### D2. Referencias `$nombre` en el parser
`StyleParser.parse(style, palette=None)` sustituye cada palabra `$nombre`, también tras `on`, por su hex. Si el nombre no existe, lanza `ColorParseError`, y `try_parse(value, palette=None)` lo convierte en `None`, como cualquier otro estilo inválido. Para `csv.column_colors` hay un `resolve_color(value, palette) -> str | None`, que reutilizan `is_color` y el loader. Sin paleta, `$x` sigue siendo inválido, como ya lo es hoy para Rich, así que el comportamiento heredado no cambia.

*Alternativa descartada:* nombres sin `$`. Chocan con los colores ANSI de Rich (`red`, `green`, `yellow`, `cyan`) y harían ambiguo `"bold red"`.

### D3. Defaults expresados con referencias
- `defaults.py`: añade `DEFAULT_PALETTE`, con los 14 colores de Dracula (`surface #2b2e3b` y `panel #313442` vienen de `dracula` de Textual; `red #ff5555`).
- `DEFAULT_UI` = `{"primary": "$purple", "secondary": "$comment", "accent": "$pink", "warning": "$orange", "error": "$red", "success": "$green", "foreground": "$foreground", "background": "$background", "surface": "$surface", "panel": "$panel"}`.
- `DEFAULT_THEME` y el `theme.json` del paquete reescriben cada hex como `$nombre` con el mismo valor. Por ejemplo, `cursor_row` pasa a `on $current_line` y `header_active`, a `bold underline $background on $yellow`. Se conservan las diferencias que ya existen entre ambos; por ejemplo, `common.boolean` es `$pink` en los defaults y `$green` en el paquete.
- `theme.json` del paquete incluye la sección `palette` completa, que sirve de ejemplo y de documentación.
- `BASE_COLORS` desaparece: solo lo usa `builder.py`.

### D4. Colores base del editor
`build_text_area_theme` obtiene la paleta con el mismo `ThemeLoader` que los estilos y monta `base_style`, `gutter_style`, `cursor_style`, `cursor_line_style`, `cursor_line_gutter_style`, `selection_style` y `bracket_matching_style` con las mismas reglas que hoy, cambiando solo el origen.

### D5. Tema de Textual propio
`theme/builder.py` añade `build_app_theme(loader=None) -> Theme`:

- Fusiona `DEFAULT_UI` ← `ui` del paquete ← `ui` del usuario. Cada valor tiene que ser `$nombre` resoluble o `#rrggbb`; si no, se queda el de la capa anterior. Los papeles desconocidos se ignoran.
- Crea `Theme(name="vg-notebook", dark=True, **roles, variables={"button-color-foreground": <background resuelto>})`.

`VgNotebookApp.__init__` hace `self.register_theme(build_app_theme())` y `self.theme = "vg-notebook"`. Con los valores por defecto, los campos coinciden con `BUILTIN_THEMES["dracula"]` sin distinguir mayúsculas. Hay un test que lo compara campo a campo, incluidos `luminosity_spread` y `text_alpha`.

*Alternativa descartada:* seguir con `dracula` y cambiar solo el editor. Es justo lo que el usuario quiere poder cambiar.

### D6. Explorador
`theme/builder.py` añade `load_explorer_styles(loader=None) -> ExplorerStyles`, con:

- `git: dict[str, str]`: `M` → `$yellow`, `A` → `$green`, `?` → `dim $green`, `U` → `bold $red` y `R` → `$cyan`, todos resueltos a hex;
- `match: str`: `bold <yellow>`.

`AsciiDirectoryTree.__init__` los carga una vez (funciona en una `App` vacía y no accede a la app); `render_label` y `_show_filter` usan `self._styles`. Se eliminan las constantes `GIT_STYLES` y `MATCH_STYLE`. Estos estilos no son configurables por token, solo a través de la paleta, para no ampliar el esquema.

### D7. Comando "edit theme"
- Se añade `("edit theme", "edit_theme", "Open ./theme.json to change the colour palette")` a `EditorCommandProvider.COMMANDS`.
- `VgNotebookApp.action_edit_theme()`:
  1. Calcula `path = ThemeLoader().user_theme_path`.
  2. Si no existe, lo crea con `atomic_write_text(path, json.dumps({"palette": loader.palette()}, indent=4) + "\n")`. Si falla con `OSError`, avisa con `notify(..., severity="error")` y no abre nada.
  3. Llama a `_open_file_in_tab(path)`, que no duplica la pestaña si ya está abierta.
  4. Avisa con `Theme changes apply after restarting`.
- `_refresh_sidebar()` muestra el fichero nuevo en el explorador.

## Risks / Trade-offs

- [Registrar el tema en `__init__`, antes de montar la app] → Textual 8 guarda el tema en `_registered_themes` y el setter de `theme` valida contra `available_themes`, así que funciona antes de montar. La tarea 2.4 lo verifica con un test. Si fallara, se registraría al principio de `on_mount`.
- [Tests que comparan con hex literales de `DEFAULT_THEME`] (`test_scoped_themes.py`, `test_theme_manager.py`) → pasan a resolver con `DEFAULT_PALETTE`; un helper de test `resolved(style)` evita duplicar la lógica.
- [Un usuario con un `theme.json` antiguo, todo en hex] → sigue funcionando sin cambios: los hex literales siguen siendo válidos, y la paleta solo afecta a los tokens que no redefine.
- [`$` en un valor heredado que antes era inválido] → antes se ignoraba y ahora puede resolverse. No hay ningún caso real: Rich nunca aceptó `$`.

## Migration Plan

No hace falta migrar nada. Para volver atrás, basta revertir el commit: un `theme.json` de usuario con `palette` o `ui` se ignoraría en esas secciones (en el formato por ámbitos se ignoran las secciones desconocidas).
