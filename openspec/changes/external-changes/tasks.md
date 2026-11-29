# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde. Guion: hoy un cambio externo en un fichero abierto no se refleja.

## 2. Implementación

- [ ] 2.1 `FileManager.disk_signature` (D1)
- [ ] 2.2 Firmas en la app: registrar al abrir, restaurar, guardar y mover (D1)
- [ ] 2.3 `TabManager.replace_editor` y `_reload_tab`: cursor, título, estado, foco y vista previa (D3)
- [ ] 2.4 `check_disk_changes` y el intervalo: recarga, pregunta, borrado, nada con diálogos abiertos y olvidar pestañas cerradas (D2)

## 3. Tests

- [ ] 3.1 `tests/test_external_changes.py`:
  - recarga sin cambios y cursor;
  - guardar no dispara;
  - con cambios: "No" conserva y no repite, "Sí" recarga;
  - borrado: un aviso y guardar recrea;
  - CSV;
  - mover y seguir vigilando.

## 4. Documentación

- [ ] 4.1 README, AGENTS.md y el punto 8 de §10 del análisis (el autoguardado sigue pendiente)

## 5. Verificación

- [ ] 5.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate external-changes --strict`
- [ ] 5.2 Recorridos guionizados sin regresiones
- [ ] 5.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
