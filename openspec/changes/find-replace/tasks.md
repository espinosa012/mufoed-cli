# Tasks

## 1. Línea base

- [ ] 1.1 Ejecutar la puerta completa y los recorridos existentes. Con un guion, comprobar que hoy `Ctrl+F` borra la palabra a la derecha y que `Ctrl+R` y `Ctrl+G` no hacen nada.
- [ ] 1.2 Añadir tests que fallan hoy (`tests/test_find_replace.py`):
  - funciones puras;
  - barra en una `App` vacía;
  - flujos en la app (buscar, reemplazar, solo lectura, CSV, ir a línea, cerrar al cambiar de pestaña).

## 2. Motor

- [ ] 2.1 `editing/search.py`: `find_matches`, `match_at_or_after`, `match_before`, `replace_all` y `parse_goto`, con tests unitarios (mayúsculas, consulta vacía, varias por línea, vuelta circular, caracteres especiales de regex).

## 3. Barra

- [ ] 3.1 `KeyEnum`: `CTRL_F`, `CTRL_R`, `CTRL_G`, `F3`, `SHIFT_F3`, `SHIFT_ENTER`, `ALT_C`, `ALT_A`
- [ ] 3.2 `ui/widgets/find_bar.py` según D2 (abrir, buscar, siguiente, anterior, contador, mayúsculas, reemplazar, reemplazar todas, solo lectura, `Tab`, `Esc`)
- [ ] 3.3 Exportarla en `ui/widgets/__init__.py`; tests en una `App` vacía

## 4. App

- [ ] 4.1 Bindings `ctrl+f` / `ctrl+r` / `ctrl+g` con prioridad, `_search_target()` y aviso en la tabla CSV
- [ ] 4.2 Cerrar la barra al activar otra pestaña o cuando el foco pasa a otro widget de `#main-tabs`
- [ ] 4.3 `EditorCommandProvider` con "find", "replace" y "go to line"

## 5. Ir a línea

- [ ] 5.1 `ui/modals/goto_line_modal.py` según D4, con error en línea y `Esc`, exportado en `ui/modals/__init__.py`
- [ ] 5.2 La app lo aplica al editor, a la vista de texto del CSV y a la tabla CSV

## 6. Documentación

- [ ] 6.1 README: atajos (`Ctrl+F`, `Ctrl+R`, `Ctrl+G`, teclas de la barra), con la nota sobre `Ctrl+H` y `Shift+Enter`; AGENTS.md: `search.py`, `FindBar`, `GotoLineModal` y el fichero de tests
- [ ] 6.2 `notes/analisis-2026-11-27.md`: marcar el punto 1 de §10 como resuelto

## 7. Verificación

- [ ] 7.1 Puerta completa en verde (comprobando los códigos de salida) y `openspec validate find-replace --strict`
- [ ] 7.2 Repetir el guion de sondeo: `Ctrl+F`, `Ctrl+R` y `Ctrl+G` hacen lo especificado
- [ ] 7.3 Recorridos guionizados existentes sin regresiones
- [ ] 7.4 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
