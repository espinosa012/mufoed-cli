# Design

## Context

- `AsciiDirectoryTree` cambia su ancho con el ratón (`styles.width`, `MIN_WIDTH` 12 y `MAX_WIDTH` 60) y, al soltar, publica `WidthChanged(width)`. La app lo guarda con `config_manager.sidebar_width`.
- `Tree` no usa `ctrl+left` ni `ctrl+right`. La app tampoco.

## Decisions

### D1. Bindings en el árbol
- `ctrl+right` → `widen_sidebar`, `ctrl+left` → `narrow_sidebar`.
- Las dos acciones llaman a `_resize_by(±2)`: ajustan el ancho a los límites, fijan `styles.width` y publican `WidthChanged`, que ya guarda la app.
- El ancho actual es `self.outer_size.width` (con el borde, igual que `styles.width`) si ya tiene tamaño; si no, el inicial. El código del ratón pasa a usar también `outer_size`: con `size` se perdía una columna en cada arrastre.

## Risks / Trade-offs

- **Guardar en cada pulsación** escribe `config.json` cada vez. Es una escritura atómica pequeña, y se acepta.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
