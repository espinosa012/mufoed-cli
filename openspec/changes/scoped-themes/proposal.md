# Proposal

## Why

El tema de vg-notebook parece organizado por lenguajes (`common`, `markdown`, `json`, `python`, `shell`, `env`, `csv`), pero el cargador aplana todas las secciones en un único diccionario y gana la última. Por ejemplo, con los valores por defecto `boolean` vale `#50fa7b` (el color de la sección `json`) en **todos** los lenguajes, en lugar del `#ff79c6` de `common`. El efecto de cada sección no es el que promete su nombre (§4.7 de `notes/analisis-2026-11-27.md`).

Además:

- **Un color inválido tira la app.** `StyleParser.parse("bold notacolor")` lanza `ColorParseError` al crear cualquier editor. La spec base solo cubre ficheros ausentes o corruptos, y la documentación afirma que el cargador es "tolerante".
- **No hay forma de personalizar el tema sin tocar el código.** El único `theme.json` vive dentro del paquete.
- **La interfaz no casa con el editor.** El editor usa colores Dracula, pero la barra lateral, las pestañas, el pie y los diálogos usan el tema por defecto de Textual.

Es el último change de la fase 2 de la hoja de ruta.

## What Changes

- **Ámbitos reales por lenguaje**: cada editor usa el ámbito `common` más el de su lenguaje, y el del lenguaje tiene prioridad:
  - Markdown usa `markdown`.
  - JSON usa `json`.
  - Python usa `python`.
  - Bash (`.sh`) usa `shell`.
  - `.env` usa `env`.
  - El resto de lenguajes solo `common`.
  - El editor CSV usa `csv`.

  Un token definido en un ámbito no afecta a los demás lenguajes.
- **Tema de usuario**: si existe `theme.json` en el directorio de trabajo, junto a `config.json`, se fusiona sobre el del paquete, que a su vez se fusiona sobre los valores por defecto. Admite el mismo formato (por ámbitos o plano, con alias). Lo eligió el usuario.
- **Estilos inválidos sin caídas**: un estilo con un color o un formato inválido se ignora y ese token usa el valor de la capa anterior (paquete o valor por defecto). El resto del tema se aplica con normalidad. Lo mismo para `csv.column_colors`: los colores inválidos se descartan.
- **Interfaz con el tema Dracula**: la aplicación usa el tema integrado `dracula` de Textual para toda la interfaz. Lo eligió el usuario.

### Fuera de alcance

- Mover `config.json` y `theme.json` a `~/.config/vg-notebook/`. Se hará en un change propio que mueva los dos juntos.
- Recargar el tema en caliente o elegir entre varios temas desde la interfaz.
- Avisar al usuario de qué estilos son inválidos (hoy no se avisa de nada; puede proponerse después).
- Caché del tema: se midió y cargar el tema cuesta ~0,1 ms por editor, así que no aporta.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `theming`:
  - "Fuente del tema" añade el tema de usuario.
  - "Formato por ámbitos" pasa a aplicar cada sección solo a su lenguaje.
  - "Tema ausente o inválido" cubre los estilos inválidos.
  - Se añaden "Colores de columnas inválidos" y "Tema de la interfaz".

## Impact

- **Código**:
  - `src/vg_notebook/theme/loader.py`, `builder.py` y `parser.py`.
  - `src/vg_notebook/editor.py`: tema por lenguaje al aplicar el lenguaje.
  - `src/vg_notebook/editing/languages.py`: ámbito de tema de cada lenguaje.
  - `src/vg_notebook/editors/csv_editor.py`.
  - `src/vg_notebook/app.py`: tema `dracula`.
- **Tests**: los de `tests/test_theme_manager.py` que dependen del diccionario aplanado se adaptan a la consulta por ámbito. Se añaden escenarios por lenguaje, de tema de usuario y de estilos inválidos.
- **Usuarios**: un `theme.json` en el directorio de trabajo pasa a tener efecto. La interfaz cambia de colores al tema Dracula. Con el tema del paquete, los colores del editor no cambian: su `common.boolean` ya vale `#50fa7b`, y `keyword`, `function` y `comment` se añaden a `common` para que los lenguajes sin ámbito los conserven.
