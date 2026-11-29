# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde. Guion: hoy salir y volver a arrancar no reabre nada, y "open recent" no existe.

## 2. Configuración

- [ ] 2.1 `ConfigManager`: `sessions` y `recent_files` con validación al leer, `session_for`, `set_session`, `recent_files` y `add_recent_file` (D1), con tests (entradas mal formadas, duplicados, límite)

## 3. Sesión

- [ ] 3.1 `TabManager.add_tab_async`; `add_tab` la usa en un worker (D3)
- [ ] 3.2 `_build_editor` extraído de `_open_file_in_tab`, sin cambiar su comportamiento
- [ ] 3.3 `_session_snapshot` y escritura al salir, en la salida directa y en `_quit_flow`, nunca si se cancela (D2)
- [ ] 3.4 `_restore_session` en `on_mount`: orden, ficheros que ya no existen, cursor, pestaña activa, y nada si se arranca con un fichero (D3)

## 4. Recientes

- [ ] 4.1 Registrar recientes al abrir y al guardar con nombre; `recent_files_provider`, acción `open_recent` y comando "open recent" (D4)

## 5. Tests

- [ ] 5.1 `tests/test_session.py`:
  - salir y volver a arrancar (orden, activa, cursor);
  - ficheros borrados;
  - pestaña sin nombre;
  - cancelar la salida;
  - arrancar con un fichero;
  - sesiones de raíces distintas;
  - recientes en la paleta.

## 6. Documentación

- [ ] 6.1 README (sesión y "open recent"), AGENTS.md y el punto 7 de §10 del análisis

## 7. Verificación

- [ ] 7.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate session-restore --strict`
- [ ] 7.2 Recorridos guionizados sin regresiones
- [ ] 7.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
