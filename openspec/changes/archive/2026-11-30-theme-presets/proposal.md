# Proposal

## Why

Con `theme-palette` se pueden cambiar los colores, pero el único tema que se distribuye es Dracula. Para usar otra paleta completa hay que escribirla a mano en `./theme.json`. El usuario ha diseñado una paleta propia (azul marino, pizarra, naranja, coral y crema) y quiere tenerla en el repositorio, junto a Dracula, lista para elegir.

Sigue lo que `theme-palette` dejó fuera de alcance ("varios temas con nombre y cambiar entre ellos") y §4.7 del análisis (`notes/analisis-2026-11-27.md`).

## What Changes

- **Temas incluidos.** La aplicación distribuye varios temas completos en `theme/themes/<nombre>.json`:
  - `dracula`: el tema actual, que se traslada desde `theme/theme.json` sin cambios y sigue siendo el tema por defecto.
  - `harbor` (nuevo): fondo azul marino `#002B5B`, paneles y selección `#2D4059`, acento naranja `#F07B3F`, coral `#EA5455` y texto crema `#F9F5EB`. Los colores que faltan se completan con tonos fríos legibles sobre el azul: `cyan` `#5fc4d9`, `green` `#8fd694`, `purple` `#b9a2e8`, `yellow` `#f6c85f` y `comment` `#8b9bb4`. En la interfaz, el color principal es el naranja y el acento, el coral.
- **Elegir el tema base.** La clave `"base"` del `theme.json` del usuario elige el tema incluido sobre el que se aplica, por ejemplo `{"base": "harbor"}`. El resto del fichero (`palette`, `ui`, tokens) se sigue aplicando encima. Si `base` falta o no es un tema conocido, se usa `dracula`.
- **Comando "select theme".** Muestra en la paleta de comandos los temas incluidos, con el actual marcado. Al elegir uno:
  - guarda `base` en `./theme.json`, creándolo si no existe y conservando el resto de su contenido;
  - avisa de que el cambio se aplica al reiniciar;
  - si ese `theme.json` tiene su propia `palette`, avisa también de que sus colores siguen teniendo prioridad sobre los del tema.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **El nombre `harbor`** (puerto al atardecer: azul marino con naranja y coral). Se puede cambiar renombrando el fichero.
- **Los colores que faltaban.** Elegí tonos fríos para distinguirlos bien del naranja y del coral, en lugar de mezclas de los cinco colores del usuario, que se confundían entre sí. Todos tienen un contraste de al menos 5:1 sobre el fondo; el coral del usuario, 3,9:1.
- **La elección va en `theme.json` (`"base"`), no en `config.json`.** Los widgets cargan el tema por su cuenta, sin acceder a la app, y `ThemeLoader` ya lee `./theme.json`. Así no hace falta llevar la configuración a cada widget.
- **Cada tema incluido es un fichero completo** (tokens, `palette` y `ui`), no solo una paleta, para que se pueda leer como ejemplo y ajustar por separado.
- **Sin recarga en caliente**, igual que `theme-palette`.

### Fuera de alcance

- Temas claros: `vg-notebook` sigue siendo un tema oscuro.
- Temas del usuario con nombre en una carpeta propia: el usuario sigue usando su `./theme.json`.
- Cambiar de tema sin reiniciar.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `theming`: la capa del paquete pasa a ser el tema incluido que elige `base` (`dracula` por defecto); se añaden el tema `harbor` y el comando "select theme".

## Impact

- **Código**:
  - `theme/themes/dracula.json` (movido desde `theme/theme.json`) y `theme/themes/harbor.json` (nuevo);
  - `theme/loader.py`: `available_themes()`, `base_name()` y la ruta del tema elegido;
  - `ui/commands.py`: `ThemeSelectProvider` y el comando "select theme";
  - `app.py`: `action_select_theme` y `on_theme_selected`;
  - `pyproject.toml`: `package-data` con `theme/themes/*.json`.
- **Tests**: `tests/test_theme_presets.py` (nuevo); `test_package.py` (ruta del tema incluido); la lista de comandos de `test_find_replace.py`.
- **Documentación**: README, AGENTS.md y el análisis.
