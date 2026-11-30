# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde. Hoy no hay copias de respaldo.

## 2. Implementación

- [ ] 2.1 `managers/backup_manager.py` (D1)
- [ ] 2.2 Copia periódica `backup_unsaved` (D2)
- [ ] 2.3 Limpieza al salir (D3)
- [ ] 2.4 Recuperación al arrancar y `_create_csv_editor(..., text=)` (D4)
- [ ] 2.5 `.gitignore` (D5)

## 3. Tests

- [ ] 3.1 `tests/test_backups.py`:
  - gestor: escribir, borrar, huérfanas, PID vivo, JSON corrupto;
  - app: copia, sin cambios, guardar o cerrar la borra, salida normal, solo lectura;
  - recuperación: texto, CSV, sin título, fichero borrado, fichero ya abierto por la sesión, rechazar.

## 4. Documentación

- [ ] 4.1 README, AGENTS.md y el punto 8 de §10 del análisis

## 5. Verificación

- [ ] 5.1 Puerta completa en verde y `openspec validate backup-recovery --strict`
- [ ] 5.2 Sondeo real: matar la app con `kill -9` y recuperar al arrancar
