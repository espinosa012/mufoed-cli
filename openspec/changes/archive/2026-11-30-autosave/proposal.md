# Proposal

## Why

Si la app o el terminal se cierran de golpe, se pierde todo lo que no se había guardado. El análisis pedía un autoguardado opcional (`notes/analisis-2026-11-27.md` §10, punto 8), y `external-changes` lo dejó pendiente. Es el siguiente change de la fase 4.

## What Changes

- **Clave `autosave_seconds` en `config.json`.** Vale 0 (desactivado) por defecto; un valor menor que 2 se sube a 2. Si es mayor que 0, cada ese número de segundos se guardan en silencio las pestañas que cumplan todo esto:
  - tienen nombre, así que no son `untitled-N`;
  - tienen cambios sin guardar;
  - no son de solo lectura.
- **Nunca pisa cambios de fuera.** Un fichero que cambió en disco desde que la app lo leyó o guardó no se autoguarda: lo resuelve la detección de cambios externos, que pregunta.
- No se autoguarda mientras hay un diálogo abierto.
- Un error al autoguardar se avisa, como al guardar a mano.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Desactivado por defecto y configurable solo en `config.json`.**
- **En silencio:** el título de la pestaña pierde el `*` y no hay aviso en cada guardado.
- **Sin copia de respaldo**, que escribiría ficheros extra en las carpetas del usuario. Queda fuera.

### Fuera de alcance

- Copias de respaldo y recuperación tras un cierre inesperado.
- Autoguardar al cambiar de pestaña o al perder el foco.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-sync`: se añade "Autoguardado".

## Impact

- **Código**:
  - `ConfigManager.autosave_seconds`;
  - `app.py`: intervalo de autoguardado y `autosave()`, que es público para los tests;
  - `TabManager.documents()`.
- **Tests**: un fichero nuevo, `tests/test_autosave.py`.
