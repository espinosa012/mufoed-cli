# Design

## Context

- Textual 8 admite `App.set_keymap({binding_id: "tecla1,tecla2"})`. Solo afecta a las bindings con `id`, de cualquier widget. Al reasignar, sustituye la tecla y quita el `key_display`, así que el pie muestra la tecla nueva formateada. Si hay choques, llama a `handle_bindings_clash(clashed, node)`, que se puede sobrescribir.
- `VgNotebookApp.BINDINGS` no tiene IDs. `_APP_SHORTCUT_ACTIONS` se calcula a partir de sus acciones.
- `ConfigManager` valida cada clave al leer.

## Decisions

### D1. IDs
- Cada `Binding` de `VgNotebookApp.BINDINGS`, incluidas las de `select_tab_N`, recibe `id=<acción>`.
- En `KeyboardTextArea`, las de `duplicate_selection_or_line` y `toggle_word_wrap` reciben su ID.
- `CONFIGURABLE_SHORTCUTS: frozenset[str]` es el conjunto de esos IDs: el de la app se calcula a partir de `BINDINGS`, más los dos del editor.

### D2. Lectura y validación
- `ConfigManager.keybindings -> dict[str, str]` conserva solo los pares de cadenas no vacías.
- `VgNotebookApp._load_keymap()` separa:
  - **válidos**: el ID está en `CONFIGURABLE_SHORTCUTS` y cada tecla de la lista cumple `^[a-z0-9_]+(\+[a-z0-9_]+)*$`, tras quitar espacios y pasar a minúsculas;
  - **ignorados**: el resto.
- En `on_mount`, si hay válidos, llama a `self.set_keymap(válidos)`. Si hay ignorados, avisa con `Ignored shortcuts in config.json: <ids>`.

### D3. Choques
`handle_bindings_clash` avisa una vez por conjunto de bindings con `Shortcut clash: <tecla> (<acción> is no longer bound)`. Recuerda lo avisado, porque Textual lo llama en cada pulsación mientras dura el choque.

### D4. Teclas que ya usa un widget
En Textual, las bindings del widget con foco ganan a las de la app que no tienen prioridad. Por ejemplo, `f6` es `select_line` en el `TextArea`. Lo vio un test durante la implementación: reasignar `save_file` a `f6` hacía que no funcionara dentro del editor.

Por eso, tras aplicar el keymap, si la tecla nueva de un atajo de la app sin prioridad ya la usa el editor, la vista de texto o la tabla del CSV, o el explorador (lo dicen sus `BINDINGS`), se avisa con `<tecla> is also used in <dónde> (<acción>); <id> works elsewhere`.

## Risks / Trade-offs

- **Lo que el terminal no envía** (`ctrl+shift+…` sin el protocolo kitty) no se puede usar aunque esté en el keymap. Se documenta.

## Migration Plan

La clave es opcional: los `config.json` existentes no cambian.

## Open Questions

_Ninguna._
