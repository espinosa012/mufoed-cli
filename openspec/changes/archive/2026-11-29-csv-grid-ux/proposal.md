# Proposal

## Why

La tabla y la vista de texto del CSV tienen fallos de teclado y de respuesta. Todos se han confirmado con un guion en la app real el 2026-11-29:

- **B11 — Backspace sin deshacer.** Sin estar editando, Backspace vacía la celda y `Ctrl+Z` no la recupera. `Supr` sí la apunta en el historial.
- **B12 — Alt+Shift+←/→ no seleccionan en la vista de texto.** Mueven el cursor por palabras, pero sin seleccionar.
- **B14 — La edición de una celda no se ve.** Mientras se escribe, la celda muestra el valor sin ningún cursor ni estilo que la distinga.
- **B18 — Editar la cabecera con el teclado no funciona.** `Home` / `Ctrl+↑` activan un modo cabecera invisible: el cursor sigue en la fila 1. Al escribir `X` y pulsar `Enter`, la cabecera queda igual y la fila 1 pasa a valer `X`.
- **B19 (nuevo) — Cambiar el ancho de una columna pierde la posición.** Con el cursor en la fila 41, `Ctrl+Shift+→` reconstruye la tabla y devuelve el cursor a la celda (1, 1) y el desplazamiento arriba. Pasa también al arrastrar el borde con el ratón y al editar la cabecera.
- **§6 — Rendimiento.** Cada cambio de ancho o pulsación sobre la cabecera reconstruye la tabla entera: con 10 000 filas cuesta unos 0,2 s, así que un arrastre de 10 columnas de ratón tarda unos 2 s.
- **La vista de texto no se comporta como el editor de texto:**
  - `Tab` saca el foco a la barra lateral.
  - `Ctrl+D` borra un carácter en lugar de duplicar.
  - `Escape` no quita la selección.
  - `Shift+RePág/AvPág` no seleccionan.
  - `Ctrl+Shift+←/→` seleccionan un carácter, no una palabra.
  - `Super+C/X/V` no usan el portapapeles del sistema.

Es el último change de la fase 3 de la hoja de ruta (`notes/analisis-2026-11-27.md`).

## What Changes

- **Edición visible (B14):** la celda en edición muestra el texto que se está escribiendo seguido de un cursor `▏`, con un estilo propio. Lo eligió el usuario.
- **Cabecera (B18):** `Home` / `Ctrl+↑` resaltan la celda de cabecera de la columna actual y ocultan el cursor de datos. Lo eligió el usuario.
  - `←` / `→` cambian de columna.
  - Escribir sustituye el nombre y `F2` lo edita conservándolo.
  - `Enter` confirma y baja a la fila 1. `Tab` / `Shift+Tab` confirman y cambian de columna.
  - `Esc` cancela la edición; sin edición, vuelve a los datos, igual que `↓`.
  - `Ctrl+Z` deshace los cambios de cabecera.
  - La barra de estado muestra `Rows: <n> | Header | <vista previa de la cabecera>`.
- **Backspace (B11):** sin estar editando, Backspace hace lo mismo que `Supr`: vacía la celda y `Ctrl+Z` la recupera. Lo eligió el usuario.
- **Anchos y cabecera sin reconstruir la tabla (B19, §6):** cambiar el ancho (teclado o ratón) y editar la cabecera actualizan solo esa columna. El cursor y el desplazamiento se conservan.
- Mover el cursor por la tabla deja de notificar "cambio de datos".
- **Teclado de la vista de texto (B12):** el mismo que el del editor de texto:
  - Escape, `Shift+RePág/AvPág`, palabras con `Ctrl` y `Alt` (mover, seleccionar, borrar);
  - `Ctrl+D`, portapapeles del sistema, `Ctrl+A/Z/Y`, `Ctrl+W`.

  No tiene asistentes de lenguaje ni auto-pares. `Tab` inserta un carácter de tabulación real (útil para TSV) y nunca mueve el foco; para eso sigue `Alt+Tab`. Lo eligió el usuario.

### Fuera de alcance

- Insertar o borrar columnas, ordenar o filtrar, y borrar filas.
- Insertar una fila y deshacer esa inserción siguen reconstruyendo la tabla: `DataTable` no permite insertar en medio. Conservan, eso sí, la posición del cursor que ya calculan.
- Editar el contenido de la celda con cursor movible (←/→ dentro de la celda): la edición sigue siendo de "escribir al final".
- Estilos de edición configurables en el tema.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `csv-editing`:
  - se modifican "Anchos de columna" y "Vista de texto";
  - se añaden "Celda en edición visible", "Vaciar una celda", "Edición de la cabecera" y "Teclado de la vista de texto".
- `status-bar`: "Estado de la tabla CSV" contempla la cabecera seleccionada.

## Impact

- **Código**:
  - `src/vg_notebook/editors/csv_editor.py`: `CsvGrid` (cabecera, celda en edición, Backspace, anchos en sitio) y `CsvRawEditor` (teclado compartido, Tab).
  - Módulo nuevo `src/vg_notebook/editing/text_keys.py`: un `TextArea` base con el teclado común, del que heredan `EditorTextArea` y `CsvRawEditor`.
  - `src/vg_notebook/editor.py`: pasa a heredar de esa base.
  - `src/vg_notebook/ui/status.py` y `src/vg_notebook/app.py`: estado de la cabecera.
- **Tests**:
  - los que hoy esquivan B18 llamando a `_start_edit()` / `_apply_edit_buffer()` pasan a usar teclas reales;
  - nuevos escenarios de cabecera, edición visible, Backspace, anchos y vista de texto.
- **Usuarios**:
  - `Tab` en la vista de texto del CSV ya no saca el foco;
  - `Ctrl+D` duplica en lugar de borrar.
