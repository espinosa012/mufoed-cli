# Proposal

## Why

Hoy no hay una paleta de colores que se pueda cambiar en un solo sitio:

- `theme.json` repite el mismo valor hexadecimal en muchos tokens (`#6272a4` aparece en 13 sitios del tema del paquete). Para cambiar un color hay que buscarlo y cambiarlo en todos ellos.
- El fondo, el texto, la línea del cursor y la selección del editor (`BASE_COLORS` en `theme/defaults.py`) no se pueden configurar.
- La interfaz (barra lateral, pestañas, pie, barra de estado y diálogos) usa el tema `dracula` integrado en Textual, que no se puede cambiar.
- Las marcas de git y el resaltado del filtro del explorador usan colores ANSI fijos (`yellow`, `green`, `blue`), que dependen del terminal y no casan con el resto.

El usuario quiere configurar la paleta de la aplicación y cambiarla modificando los valores hexadecimales de los colores. Continúa §4.7 del análisis (`notes/analisis-2026-11-27.md`), resuelto en parte por `scoped-themes`, que dejó la interfaz fija en `dracula`.

## What Changes

- **Sección `palette` en `theme.json`.** Una lista de colores con nombre y valor `#rrggbb`. Los nombres por defecto son los de Dracula:
  - fondos: `background`, `surface`, `panel`, `current_line`, `selection`;
  - texto: `foreground`, `comment`;
  - acentos: `cyan`, `green`, `orange`, `pink`, `purple`, `red`, `yellow`.

  Por defecto tienen los valores actuales, así que nada cambia a la vista. Se pueden añadir colores con nombres nuevos.
- **Referencias a la paleta en los estilos.** Un estilo puede usar `$nombre` donde hoy usa un color, por ejemplo `"bold $pink"` o `"on $current_line"`. El `theme.json` del paquete pasa a usar solo referencias, así que cambiar un hex de la paleta cambia todos los tokens que lo usan. Los hex literales siguen funcionando.
- **El editor usa la paleta.** Fondo, texto, números de línea, cursor, línea del cursor y selección salen de `background`, `foreground`, `comment`, `current_line` y `selection`.
- **La interfaz usa la paleta.** La app registra un tema de Textual propio, `vg-notebook`, construido con la paleta, en lugar de `dracula`. Una sección `ui` opcional asigna cada papel de Textual (`primary`, `secondary`, `accent`, `warning`, `error`, `success`, `foreground`, `background`, `surface`, `panel`) a un color de la paleta o a un hex. Los valores por defecto reproducen `dracula`.
- **Explorador.** Las marcas de git y el resaltado del filtro usan colores de la paleta (`yellow`, `green`, `red`, `cyan`) en lugar de colores ANSI.
- **Comando "edit theme".** Abre en una pestaña el `theme.json` del usuario (en el directorio de trabajo). Si no existe, lo crea con la paleta actual, listo para cambiar los hex. Los cambios se aplican al reiniciar la aplicación.
- **Tolerancia a errores.** Se mantienen las reglas actuales:
  - un color de la paleta que no sea `#rrggbb` se ignora y conserva el valor de la capa anterior;
  - un estilo que referencia un color inexistente se ignora, y el token conserva su valor anterior;
  - un papel de `ui` inválido usa su valor por defecto.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **La paleta vive en `theme.json`**, no en `config.json`. Así hereda las capas del tema: el usuario solo escribe los colores que cambia.
- **Referencias con `$`.** Sin el prefijo, nombres como `red`, `green` o `yellow` chocarían con los colores ANSI que Rich ya entiende. El `$` es la misma convención que las variables de Textual CSS.
- **Solo `#rrggbb` en la paleta**, que es lo que pidió el usuario y lo que aceptan tanto Rich como Textual.
- **Sin recarga en caliente.** Se aplica al reiniciar, como `keybindings`. Volver a aplicar el tema a editores, tablas CSV y CSS ya montados añade bastante riesgo para poco beneficio.

### Fuera de alcance

- Recargar el tema sin reiniciar.
- Editor visual de colores o selector de color.
- Varios temas con nombre y cambiar entre ellos (claro/oscuro).
- Mover `theme.json` al directorio de configuración del usuario (§4.8 del análisis, sigue pendiente).
- Los estilos de la tabla CSV que no son colores (`EDITING_STYLE`, `HEADER_SELECTED_STYLE`).
- El shim `theme/theme_manager.py`, que conserva su comportamiento.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `theming`: añade la paleta, las referencias `$nombre`, los colores base del editor, la sección `ui` y el comando "edit theme"; la interfaz deja de usar `dracula` y pasa a usar el tema `vg-notebook`.
- `file-explorer`: el resaltado del filtro usa el color `yellow` de la paleta. (Los colores de las marcas de git no estaban especificados; se añaden en `theming`.)

## Impact

- **Código**:
  - `theme/defaults.py`: `DEFAULT_PALETTE`, `DEFAULT_UI`; `DEFAULT_THEME` con referencias; adiós a `BASE_COLORS`.
  - `theme/parser.py`: resolver `$nombre` con una paleta.
  - `theme/loader.py`: capas de `palette` y `ui`, que no son ámbitos de tokens.
  - `theme/builder.py`: colores base desde la paleta; nuevo `build_app_theme()` → `textual.theme.Theme`.
  - `theme/theme.json`: sección `palette` y estilos con referencias.
  - `app.py`: registra `vg-notebook` y nueva `action_edit_theme`.
  - `ui/commands.py`: comando "edit theme".
  - `ui/widgets/ascii_directory_tree.py`: `GIT_STYLES` y `MATCH_STYLE` desde la paleta.
- **Tests**: `tests/test_theme_palette.py` (nuevo); `test_scoped_themes.py` (el test de `dracula`); la lista de comandos de la paleta en `test_find_replace.py`.
- **Documentación**: README (sección Theme), AGENTS.md y el análisis.
- **Dependencias**: ninguna nueva (`textual.theme.Theme` es API pública de Textual 8).
