# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy `keybindings` en `config.json` no tiene efecto.

## 2. Implementación

- [x] 2.1 IDs en las bindings de la app y en las dos del editor; `CONFIGURABLE_SHORTCUTS` (D1)
- [x] 2.2 `ConfigManager.keybindings`; `_load_keymap` y `set_keymap` en `on_mount`, con el aviso de ignorados (D2)
- [x] 2.3 `handle_bindings_clash`, que avisa una vez (D3)

## 3. Tests

- [x] 3.1 `tests/test_shortcuts_config.py`:
  - reasignar `find` (la tecla nueva funciona y la vieja no);
  - varias teclas;
  - el pie muestra la nueva;
  - ID desconocido;
  - tecla no válida;
  - un atajo del editor;
  - choque con aviso único;
  - `config.json` con tipos incorrectos.

## 4. Documentación

- [x] 4.1 README (sección de configuración con la lista de IDs), AGENTS.md y el punto 11 de §10 del análisis

## 5. Verificación

- [x] 5.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate configurable-shortcuts --strict`
- [x] 5.2 Recorridos guionizados sin regresiones
- [x] 5.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
