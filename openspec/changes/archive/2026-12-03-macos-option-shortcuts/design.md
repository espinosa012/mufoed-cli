# Design

## Context

Ver proposal.md (Why) para el diagnóstico. Lo que condiciona el diseño (comprobado con Textual 8.2.6, en apps de prueba fuera del repo):

- El parser de Textual convierte `π` en una tecla `π` con carácter `π`, y `©` en `copyright_sign`. Un `Binding("alt+p,π", ...)` admite esos nombres; los caracteres sueltos se normalizan con el mismo criterio.
- **Textual quita de los ancestros los bindings de teclas que el widget enfocado consume.** `Screen._binding_chain` borra del mapa de cada ancestro las teclas para las que el widget enfocado devuelve `check_consume_key(key, character) == True`. `TextArea` e `Input` consumen cualquier carácter imprimible. Por eso un `Binding("π", ..., priority=True)` en la app no se dispara con el editor enfocado. Después del filtro, `_binding_chain` aplica el keymap de la app (`set_keymap`).
- Los bindings propios del widget enfocado no se filtran. Por eso un `Ω` en `KeyboardTextArea.BINDINGS` sí ganaría, incluso en Linux, y hay que condicionarlo a la plataforma.
- Un binding no prioritario llega tarde para un carácter imprimible: `TextArea._on_key` lo inserta y detiene el evento antes.
- `check_consume_key` es un método público de `Widget`, `TextArea` e `Input`.
- `Ctrl+T` (`\x14`) llega desde cualquier terminal y ningún widget de la app ni de Textual que usemos lo tiene asignado. `TextArea` usa `ctrl+e/k/u/w/f/d…`, pero no `ctrl+t`.
- `_apply_keymap()` ya valida `ConfigManager.keybindings` y llama a `set_keymap` al montar. Los bindings de la app tienen `id=<acción>` y `toggle_word_wrap` tiene `id`.

## Goals / Non-Goals

**Goals:**
- Que los alias de `Option` dependan de la plataforma **en tiempo de ejecución**, para poder probarlos en Linux (CI) con `monkeypatch`.
- Un único sitio que declare qué carácter corresponde a cada letra.

**Non-Goals:**
- Detectar la distribución de teclado o el terminal.
- Hacer configurables por el usuario los atajos de la barra de búsqueda: reciben `id`, pero no se añaden a `configurable_shortcuts()`.

## Decisions

### 1. Mapa de teclas de la plataforma, mezclado debajo del del usuario

`editing/keys.py`:

- `is_macos() -> bool`: lee `sys.platform == "darwin"` en cada llamada, para que los tests puedan sustituirlo.
- `MACOS_OPTION_CHARACTERS: dict[str, tuple[str, ...]]`: `{"p": ("π",), "z": ("Ω",), "c": ("ç", "©"), "a": ("å",)}`.
- `OPTION_SHORTCUTS: dict[str, str]`: el id de cada binding y su tecla `alt+<letra>`: `toggle_split_preview` → `alt+p`, `toggle_word_wrap` → `alt+z`, `find_toggle_case` → `alt+c`, `find_replace_all` → `alt+a`.
- `platform_keymap() -> dict[str, str]`: `{}` fuera de macOS. En macOS, cada id con `"alt+p,π"`, etc.
- `option_character_keys() -> frozenset[str]`: los nombres de tecla de esos caracteres (`π`, `Ω`, `ç`, `copyright_sign`, `å`) en macOS, y vacío fuera.

`VgNotebookApp._apply_keymap()` pasa a `set_keymap({**platform_keymap(), **valid_user_keymap})`. El usuario gana por id, que es lo que pide la spec. El aviso de choques con teclas del editor sigue mirando solo el keymap del usuario.

*Alternativas descartadas:*
- (a) Poner los caracteres fijos en `BINDINGS`, calculados al importar con `sys.platform`: no se puede probar el caso de macOS en CI, y el `Ω` propio del editor ganaría siempre.
- (b) Interceptar en `on_key` de cada widget: no ve el evento antes que `TextArea._on_key`.

### 2. Los bindings afectados pasan a ser prioritarios y el editor deja pasar esos caracteres

- `toggle_split_preview` en la app pasa a `priority=True`. `alt+p` no lo usa ningún widget, así que no cambia nada fuera de macOS. Sin prioridad, `π` se insertaría antes de llegar al binding.
- `toggle_word_wrap` ya es prioritario.
- `KeyboardTextArea.check_consume_key` y el `Input` de `FindBar` (subclase `FindInput`) devuelven `False` para `option_character_keys()`, y si no, delegan en el padre.

  Hoy el keymap se aplica después del filtro, así que no haría falta. Pero ese orden es un detalle interno de Textual. Con la sobrescritura, la intención queda explícita y no se rompe si Textual cambia el orden.

### 3. La barra de búsqueda usa bindings en lugar de `on_key` para `Alt+C` / `Alt+A`

`FindBar.BINDINGS` contendrá:

- `Binding("alt+c", "toggle_case", priority=True, id="find_toggle_case")`;
- `Binding("alt+a", "replace_all", priority=True, id="find_replace_all")`.

Además se añaden `action_toggle_case` / `action_replace_all`, que llaman a los métodos existentes. Se quitan las dos entradas del diccionario de `on_key`.

Las razones: `Input._on_key` consume `ç` antes que `FindBar.on_key`, y el keymap solo se aplica a bindings con `id`. En una `App` vacía (sin keymap) `Alt+C` / `Alt+A` siguen funcionando.

### 4. `Ctrl+T` como segunda tecla de `toggle_view`

`Binding("ctrl+comma,ctrl+t", "toggle_view", ..., key_display="Ctrl+T")` en la app, y lo mismo en `CsvEditor`. Así el pie muestra la tecla que siempre funciona. `KeyEnum.CTRL_T` es nuevo.

El README nombra las dos teclas. Los mensajes `Switch to the text view (Ctrl+,)` pasan a `(Ctrl+T)`.

### 5. Etiquetas

`shortcut_label(label: str, *, macos: bool | None = None) -> str` sustituye `Alt+` por `Option+` cuando `macos` es verdadero (por defecto, `is_macos()`).

`VgNotebookApp.get_key_display(binding)` es el hook público de Textual que consulta el pie de atajos. Devuelve `shortcut_label(super().get_key_display(binding))`, así que la etiqueta se decide al pintar y no al importar, y se prueba con `monkeypatch` de `is_macos`. Los `key_display` de los bindings siguen diciendo `Alt+…`.

*Cambio durante la implementación:* el borrador calculaba `key_display` al importar. El hook evita depender de `sys.platform` en el cuerpo de la clase y permite probar el caso de macOS en Linux.

*Alternativa:* `⌥P`. Se descarta porque el usuario habla de "option +" y `⌥` no se ve bien en todas las fuentes de terminal.

### 6. Comandos de paleta

`EditorCommandProvider.COMMANDS` gana:

- `("toggle view", "toggle_view", …)`;
- `("toggle focus", "toggle_focus", …)`;
- `("insert row", "insert_row", …)`.

`VgNotebookApp.action_insert_row()`:

- si la pestaña activa es un `CsvEditor` con `current_view == "grid"`, llama a `grid.action_insert_row_below()` y enfoca la tabla;
- si no, avisa con `Insert row works in a CSV table`.

## Risks / Trade-offs

- [En macOS ya no se pueden escribir `π`, `Ω` en el editor, ni `ç`, `©`, `å` en la barra de búsqueda] → El README explica cómo recuperarlos con `keybindings` (`"toggle_split_preview": "alt+p"`). En la distribución española `ç` tiene tecla propia, y `Option+C` (`©`) solo se pierde en la barra de búsqueda.
- [`π` dispara la vista dividida aunque el foco esté en el explorador o en una modal] → `check_action` ya desactiva los atajos de la app con una modal abierta. En el explorador, `alt+p` ya hacía lo mismo.
- [Una distribución no listada escribe otro carácter] → Funciona `Alt` si el terminal trata `Option` como `Meta`, y si no, `keybindings`.
- [`Ctrl+T` choca con un atajo futuro de Textual] → Si pasa, el test de pie de atajos o el de `Ctrl+T` lo detectará al actualizar Textual.

## Migration Plan

No hay datos que migrar. Un `keybindings` de usuario con `toggle_view` o `toggle_split_preview` sigue sustituyendo las teclas de serie.
