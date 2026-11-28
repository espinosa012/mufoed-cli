# Design

## Context

- `ThemeLoader.load()` fusiona `DEFAULT_THEME` con **un** fichero (el `theme.json` del paquete o la ruta que se le pase), organizado por ámbitos. Después, `_parse_merged_theme` recorre los ámbitos en orden (`common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`) y vuelca todo en un único diccionario token → `Style`. Si dos ámbitos definen el mismo token, gana el último (`boolean`: `json` pisa a `common`).
- `build_text_area_theme()` construye un único `TextAreaTheme` llamado `vg_notebook` con ese diccionario aplanado, y `EditorTextArea.__init__` lo registra para todos los lenguajes.
- `StyleParser.parse` delega en `rich.style.Style.parse`, que lanza `StyleSyntaxError` o `ColorParseError` ante un valor inválido. Ningún llamador lo captura.
- `load_csv_theme()` lee `column_colors`, `header_active` y `cursor_row` del mismo diccionario aplanado. Solo comprueba que `column_colors` sea una lista de cadenas, no que sean colores válidos.
- El registro de lenguajes (`editing/languages.py`) ya es la fuente única por lenguaje. No sabe qué ámbito de tema le corresponde a cada uno.
- `VgNotebookApp` no fija ningún tema de Textual, así que usa `textual-dark`.

## Goals / Non-Goals

**Goals**
- Cada lenguaje ve `common` más su propio ámbito, sin interferencias entre lenguajes.
- Tres capas: valores por defecto ← paquete ← usuario (`./theme.json`).
- Ningún valor de tema puede tirar la aplicación.
- La interfaz usa el tema `dracula` de Textual.

**Non-Goals**
- Directorio de configuración XDG, recarga en caliente, selector de temas o avisos de valores inválidos.
- Cambiar los colores del tema del paquete, salvo lo que exija la nueva semántica.
- Caché: construir un tema cuesta ~0,1 ms.

## Decisions

### D1. El ámbito de tema es un atributo del lenguaje
Se añade `theme_scope: str | None` a `LanguageSupport`:

| Lenguaje | `theme_scope` |
|---|---|
| `markdown` | `markdown` |
| `json` | `json` |
| `python` | `python` |
| `bash` | `shell` |
| `env` | `env` |
| resto | `None` (solo `common`) |

*Alternativa descartada:* un diccionario lenguaje → ámbito en `theme/`. Duplicaría el registro y rompería la regla de que añadir un lenguaje consiste en añadir una sola entrada.

### D2. El cargador conserva los ámbitos
`ThemeLoader` pasa a producir `dict[scope, dict[token, valor crudo]]` ya fusionado por capas, y ofrece:

- `styles_for(scope: str | None) -> dict[str, Style]`: los estilos de `common` y, encima, los de `scope`, ya parseados. Los alias se aplican dentro de cada ámbito.
- `csv_styles() -> ...`: los estilos de `common` más los de `csv`, para `load_csv_theme`.
- `load()` se mantiene con su semántica actual (diccionario aplanado) para la compatibilidad de `load_theme` y del shim `theme_manager`, pero ningún código de `src/` lo usa ya.

`build_text_area_theme(theme_path=None, *, scope=None)` construye el tema con `styles_for(scope)` y lo nombra `vg_notebook-<scope>` (o `vg_notebook` si no hay ámbito). `EditorTextArea._apply_language` registra y activa el tema de `support.theme_scope` cada vez que cambia el lenguaje, y deja de registrarlo en `__init__`.

*Alternativa descartada:* un solo `TextAreaTheme` con tokens prefijados por lenguaje. Las consultas de tree-sitter emiten nombres genéricos (`boolean`, `string`) y habría que reescribir todas las consultas.

### D3. Capas
`ThemeLoader(theme_path=None, user_theme_path=None)` admite dos argumentos:

- `theme_path`: sustituye al `theme.json` del paquete, como hasta ahora; lo usan los tests.
- `user_theme_path`: si es `None`, vale `Path.cwd() / "theme.json"`, que es donde vive `config.json` (`ConfigManager` también lo resuelve contra el directorio de trabajo).

Cada capa se carga con las reglas actuales: debe ser un objeto JSON, en formato por ámbitos o plano, y con alias. Se fusiona token a token sobre la anterior. Una capa ausente, ilegible o que no sea un objeto se ignora.

Riesgo: en el directorio del repo no hay `theme.json` (el del paquete está en `src/vg_notebook/theme/`), así que ejecutar la app desde el repo no toma el tema por accidente. Los tests hacen `chdir` a `tmp_path` (fixture autouse), así que tampoco lo ven.

### D4. Validación por token
`StyleParser.try_parse(value) -> Style | None` devuelve `None` ante `StyleSyntaxError` o `ColorParseError`, o si el valor no es una cadena.

La fusión **valida antes de sobrescribir**: si el valor de una capa no se puede parsear, se ignora y el token conserva el de la capa anterior. Así se cumple "conserva el valor de la capa anterior", no solo el valor por defecto. Los valores por defecto se suponen válidos y hay un test que lo comprueba.

`column_colors` filtra los elementos con `rich.color.Color.parse`. Si la lista queda vacía, la capa se ignora.

`StyleParser.parse` sigue lanzando su excepción (API pública). Solo la fusión usa `try_parse`.

### D5. Tema de la interfaz
`VgNotebookApp.__init__` hace `self.theme = "dracula"`. Es un tema integrado de Textual ≥ 0.86 (`"dracula" in App().available_themes`), así que no hace falta registrarlo. Los colores del editor siguen saliendo de `BASE_COLORS` porque `TextAreaTheme` define fondo y primer plano propios.

### D6. `keyword`, `function` y `comment` también en `common`
Al aplanar, los lenguajes sin ámbito propio (toml, yaml, html, css, javascript, typescript, sql) heredaban `keyword`, `function` y `comment` de las secciones `python` y `shell`. Con ámbitos reales perderían esos colores. Se añaden a `common`, con los mismos valores, tanto en `DEFAULT_THEME` como en el `theme.json` del paquete.

## Risks / Trade-offs

- **Colores con el tema del paquete**: no cambian. Su `common.boolean` ya vale `#50fa7b` y D6 conserva lo que heredaban los lenguajes sin ámbito; el volcado de estilos resueltos antes/después es idéntico salvo el nombre del tema. Solo cambia algo con los valores por defecto (sin `theme.json` del paquete) o con un tema de usuario que defina el mismo token en varios ámbitos, que es justo la corrección que se busca.
- **Varios temas registrados**: cada `EditorTextArea` registra su tema en su propia instancia (`register_theme` es por widget), así que no hay estado global que se ensucie.
- **El CSS de la app usa colores fijos** (`#282a36`, etc.) en algunos widgets. Con `dracula` se ven igual. No se migran a variables `$background` en este change.

## Migration Plan

No hace falta migrar nada: un `theme.json` en el directorio de trabajo es opcional, y los temas planos y los alias siguen funcionando.

## Open Questions

_Ninguna._
