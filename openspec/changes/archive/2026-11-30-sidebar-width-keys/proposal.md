# Proposal

## Why

El ancho del explorador solo se puede cambiar arrastrando su borde con el ratón (`notes/analisis-2026-11-27.md` §10, punto 6; `tasklist.md` #16). En un editor de terminal debería poder hacerse con el teclado. Es el siguiente change de la fase 4.

## What Changes

- Con el foco en el explorador, `Ctrl+→` lo ensancha 2 columnas y `Ctrl+←` lo estrecha 2, dentro de los límites de siempre (12–60).
- El ancho se guarda en `config.json` igual que al arrastrar con el ratón, y se restaura al arrancar.
- **Arreglo encontrado al implementar:** el redimensionado con el ratón medía el ancho sin el borde (`size` en lugar de `outer_size`). Cada arrastre empezaba una columna más estrecho y guardaba una menos de la que se veía. Ahora se usa el ancho exterior en los dos casos.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **`Ctrl+←/→`**, libres en el árbol y coherentes con `Ctrl+Shift+←/→` de las columnas del CSV. Las teclas imprimibles ya filtran el árbol, así que no se usan.

### Fuera de alcance

- Atajo global para el ancho fuera del explorador.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-explorer`: se añade "Ancho con el teclado".

## Impact

- **Código**:
  - `AsciiDirectoryTree`: bindings y `action_widen` / `action_narrow`, que publican el `WidthChanged` existente;
  - `KeyEnum`.
- **Tests**: un fichero nuevo, `tests/test_sidebar_width.py`.
