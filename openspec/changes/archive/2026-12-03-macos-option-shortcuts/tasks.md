# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde (`uv run ruff check`, `uv run pyright` con 0 errores, `uv run pytest`) antes de tocar código, en la rama `feat/macos-option-shortcuts`

## 2. Teclas de la plataforma (D1, D5)

- [x] 2.1 En `editing/keys.py`:
  - `KeyEnum.CTRL_T`;
  - `is_macos()`;
  - `MACOS_OPTION_CHARACTERS`;
  - `OPTION_SHORTCUTS`;
  - `platform_keymap()`;
  - `option_character_keys()`;
  - `shortcut_label()`.

  Verificación: tests unitarios en `tests/test_macos_shortcuts.py`. Comprueban que con `is_macos` → False ambas funciones devuelven vacío, que con True dan `alt+p,π` y los nombres `π, Ω, ç, copyright_sign, å`, y que `shortcut_label("Alt+Tab", macos=True) == "Option+Tab"`.
- [x] 2.2 `_apply_keymap()` mezcla `platform_keymap()` debajo del keymap válido del usuario. Los avisos de ids ignorados y de choques con el editor siguen mirando solo el keymap del usuario.

  Verificación: tests con `monkeypatch` de `is_macos`:
  - `π` en un `.md` muestra la vista dividida y no se inserta;
  - en Linux, `π` se inserta;
  - con `"keybindings": {"toggle_split_preview": "alt+p"}`, `π` se inserta;
  - `test_shortcuts_config.py` sigue en verde.

## 3. Editor y barra de búsqueda (D2, D3)

- [x] 3.1 `toggle_split_preview` pasa a `priority=True`. `KeyboardTextArea.check_consume_key` deja pasar `option_character_keys()`.

  Verificación: tests de que en macOS `Ω` alterna el ajuste de línea (aviso `Word wrap on` en un `.py`) sin cambiar el texto, también en la vista de texto del CSV. En Linux, `Ω` se inserta.
- [x] 3.2 Cambios en `FindBar`:
  - bindings `alt+c` / `alt+a` prioritarios con id `find_toggle_case` / `find_replace_all`, y sus acciones;
  - se quitan esas entradas de `on_key`;
  - subclase `FindInput` con `check_consume_key`.

  Verificación:
  - `tests/test_find_replace.py` en verde, incluido `FindBar` en una `App` vacía con `Alt+C`;
  - test nuevo: en macOS `©` y `ç` alternan mayúsculas sin escribirse, y `å` reemplaza todas;
  - en Linux, `ç` se escribe en el campo.

## 4. Ctrl+T, etiquetas y paleta (D4, D5, D6)

- [x] 4.1 `toggle_view` con `ctrl+comma,ctrl+t` y `key_display="Ctrl+T"` en la app y en `CsvEditor`. Los avisos `Switch to the text view (Ctrl+T)`.

  Verificación: tests de que `Ctrl+T` alterna la vista previa de un `.md` y las vistas de un CSV, y de que `Ctrl+,` sigue funcionando (`test_markdown_preview.py`, `test_csv_editor.py`).
- [x] 4.2 `VgNotebookApp.get_key_display` aplica `shortcut_label` a las etiquetas del pie (D5).

  Verificación: test de que el pie de atajos muestra `Option+Tab` con `is_macos` → True, y `Alt+Tab` con False.
- [x] 4.3 Comandos "toggle view", "toggle focus" e "insert row", y `action_insert_row`.

  Verificación: tests con la paleta real:
  - "toggle view" en un `.md`;
  - "toggle focus" del editor al explorador y de vuelta;
  - "insert row" con la tabla activa (3 filas, cursor en la nueva);
  - "insert row" en un `.md` (aviso, sin cambios).

## 5. Documentación

- [x] 5.1 `README.md`:
  - `Ctrl+T` junto a `Ctrl+,`;
  - comandos nuevos de la paleta;
  - sección "macOS": `Option`, los caracteres aceptados, cómo recuperarlos con `keybindings`, que `Option+Tab` / `Option+Enter` necesitan un terminal con protocolo kitty o la paleta, y el aviso de `Option+Backspace` con `Option` como `Meta`.

  Verificación: revisión del diff.
- [x] 5.2 `AGENTS.md`:
  - `platform_keymap` y `check_consume_key` en "Configurable shortcuts" / "Shortcuts";
  - `Ctrl+T`;
  - `test_macos_shortcuts.py` en la lista de tests.

  Verificación: revisión del diff.

## 6. Verificación

- [x] 6.1 Puerta completa en verde comprobando los códigos de salida:
  - `uv run ruff check`;
  - `uv run ruff format --check`;
  - `uv run pyright` con 0 errores;
  - `uv run pytest`;
  - `openspec validate macos-option-shortcuts --strict`.
- [x] 6.2 Prueba real en macOS: arrancar `uv run vg-notebook` en Terminal.app y comprobar que `Option+P`, `Option+Z` y `Ctrl+T` funcionan en un `.md`.

  Hecho: la app real se probó en un pseudoterminal de macOS con los bytes que envía Terminal.app. `π` no se insertó y abrió la vista dividida, y `Ctrl+T` abrió la vista previa. El usuario aprobó archivar el 2026-12-03.

## Workflow follow-up

- Archivar con `/opsx:archive` cuando el usuario lo confirme.
