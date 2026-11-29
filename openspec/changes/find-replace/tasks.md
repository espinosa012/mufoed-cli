# Tasks

## 1. Línea base

- [x] 1.1 Ejecutar la puerta completa y los recorridos existentes. Con un guion, comprobar que hoy `Ctrl+F` borra la palabra a la derecha y que `Ctrl+R` y `Ctrl+G` no hacen nada.
- [x] 1.2 Añadir tests que fallan hoy (`tests/test_find_replace.py`):
  - funciones puras;
  - barra en una `App` vacía;
  - flujos en la app (buscar, reemplazar, solo lectura, CSV, ir a línea, cerrar al cambiar de pestaña).

## 2. Motor

- [x] 2.1 `editing/search.py`: `find_matches`, `match_at_or_after`, `match_before`, `replace_all` y `parse_goto`, con tests unitarios (mayúsculas, consulta vacía, varias por línea, vuelta circular, caracteres especiales de regex).

## 3. Barra

- [x] 3.1 `KeyEnum`: `CTRL_F`, `CTRL_R`, `CTRL_G`, `F3`, `SHIFT_F3`, `SHIFT_ENTER`, `ALT_C`, `ALT_A`
- [x] 3.2 `ui/widgets/find_bar.py` según D2 (abrir, buscar, siguiente, anterior, contador, mayúsculas, reemplazar, reemplazar todas, solo lectura, `Tab`, `Esc`)
- [x] 3.3 Exportarla en `ui/widgets/__init__.py`; tests en una `App` vacía

## 4. App

- [x] 4.1 Bindings `ctrl+f` / `ctrl+r` / `ctrl+g` con prioridad, `_search_target()` y aviso en la tabla CSV
- [x] 4.2 Cerrar la barra al activar otra pestaña o cuando el foco pasa a otro widget de `#main-tabs`
- [x] 4.3 `EditorCommandProvider` con "find", "replace" y "go to line"

## 5. Ir a línea

- [x] 5.1 `ui/modals/goto_line_modal.py` según D4, con error en línea y `Esc`, exportado en `ui/modals/__init__.py`
- [x] 5.2 La app lo aplica al editor, a la vista de texto del CSV y a la tabla CSV

## 5b. Barra de estado visible (B22)

- [x] 5b.1 Quitar el acoplamiento de `#status-bar` y de `FindBar`; `#workspace` con `height: 1fr`. Test: en pantalla, la barra de estado está justo encima del `Footer` y la barra de búsqueda encima de la de estado, sin solaparse

## 6. Documentación

- [x] 6.1 README: atajos (`Ctrl+F`, `Ctrl+R`, `Ctrl+G`, teclas de la barra), con la nota sobre `Ctrl+H` y `Shift+Enter`; AGENTS.md: `search.py`, `FindBar`, `GotoLineModal` y el fichero de tests
- [x] 6.2 `notes/analisis-2026-11-27.md`: marcar el punto 1 de §10 como resuelto y añadir B22

## 7. Verificación

- [x] 7.1 Puerta completa en verde (comprobando los códigos de salida) y `openspec validate find-replace --strict`
- [x] 7.2 Repetir el guion de sondeo: `Ctrl+F`, `Ctrl+R` y `Ctrl+G` hacen lo especificado
- [x] 7.3 Recorridos guionizados existentes sin regresiones
- [ ] 7.4 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
