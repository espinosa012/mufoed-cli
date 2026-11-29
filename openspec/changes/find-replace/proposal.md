# Proposal

## Why

El editor no puede buscar, reemplazar ni saltar a una línea: es lo que más se echa en falta (`notes/analisis-2026-11-27.md` §10, punto 1). Es el primer change de la fase 4 de la hoja de ruta.

## What Changes

- **Buscar (`Ctrl+F`, o "find" en la paleta)**: abre una barra de búsqueda encima de la barra de estado, con el texto seleccionado si es de una línea.
  - Al escribir, selecciona la primera coincidencia desde el cursor.
  - `Enter` / `F3` van a la siguiente y `Shift+Enter` / `Shift+F3` a la anterior. Al llegar al final se vuelve al principio.
  - La barra muestra `3/12` o `No results`.
  - `Alt+C` alterna mayúsculas/minúsculas. Por defecto no las distingue.
  - `Esc` cierra la barra y devuelve el foco al editor, con la coincidencia seleccionada.
- **Reemplazar (`Ctrl+R`, o "replace" en la paleta)**: la misma barra con un segundo campo.
  - En ese campo, `Enter` reemplaza la coincidencia actual y pasa a la siguiente.
  - `Alt+A` reemplaza todas de una vez, y un solo `Ctrl+Z` lo deshace.
  - `Tab` pasa de un campo a otro.
  - En un fichero de solo lectura (PDF) no se puede reemplazar.
- **Ir a línea (`Ctrl+G`, o "go to line" en la paleta)**: un diálogo que acepta `línea` o `línea:columna`.
  - En la tabla CSV va a la fila de datos indicada.
  - Un valor fuera de rango o mal escrito muestra un error sin cerrar el diálogo.
- Buscar y reemplazar funcionan en el editor de texto y en la vista de texto del CSV. En la tabla CSV, `Ctrl+F` / `Ctrl+R` avisan de que hay que pasar a la vista de texto (`Ctrl+,`).
- La barra se cierra al cambiar de pestaña o de vista.
- **B22 (nuevo): la barra de estado no se veía.** Estaba acoplada abajo, igual que el pie de atajos, y en Textual dos widgets acoplados al mismo borde se solapan. El pie la tapaba, también después de `editor-keyboard-ux`, cuyos tests solo leían su contenido. Lo encontré al colocar la barra de búsqueda. Ahora la barra de búsqueda y la de estado están en el flujo normal, encima del pie, y un test comprueba en pantalla que se ven.

### Decisiones tomadas sin preguntar

El usuario pidió no preguntar más. Elegí lo recomendable en cada caso:

- **`Ctrl+R` en lugar de `Ctrl+H`.** Los terminales envían `Ctrl+H` como Backspace (`\x08`) y Textual la convierte en `backspace`.
- **Barra acoplada y no diálogo**, para seguir viendo el texto y poder volver a él.
- **Texto literal, sin expresiones regulares ni "palabra completa".** Eso queda para un change posterior.

### Fuera de alcance

- Resaltar todas las coincidencias a la vez: `TextArea` no tiene API para resaltados extra.
- Búsqueda en todos los ficheros o en la tabla CSV.
- Expresiones regulares y "palabra completa".

## Capabilities

### New Capabilities

- `text-search`: buscar, reemplazar e ir a línea.

### Modified Capabilities

- `status-bar`: se añade "Barra de estado visible".

## Impact

- **Código**:
  - módulo puro `src/vg_notebook/editing/search.py`;
  - widget `src/vg_notebook/ui/widgets/find_bar.py`;
  - modal `src/vg_notebook/ui/modals/goto_line_modal.py`;
  - comandos de la paleta en `ui/commands.py`;
  - bindings y orquestación en `app.py`;
  - `KeyEnum` gana las teclas nuevas.
- **Tests**: un fichero nuevo, `tests/test_find_replace.py`, con el módulo puro, la barra en una `App` vacía y los flujos en la app.
- **Usuarios**:
  - `Ctrl+F` deja de borrar la palabra a la derecha en el editor; siguen `Ctrl+Supr` y `Alt+Supr`.
  - `Ctrl+R` y `Ctrl+G` no hacían nada.
