# Design

## Context

- **Modales actuales** (`src/vg_notebook/ui/modals/`): `SaveDiscardCancelModal`, `ConfirmModal`, `DeleteConfirmModal`, `InfoModal` y `SettingsModal` son `ModalScreen` que reciben un callback y llaman a `app.pop_screen()` a mano. Desde B19, todos cierran antes de invocar el callback.
  - `SettingsModal` no valida: la app valida en el callback y cierra el diálogo ella misma.
  - `FilenamePromptModal` es un `Container` que `app.mount(...)` añade a la pantalla actual y que se elimina con `self.remove()` (B4).
- **Flujos encadenados** en `app.py`:
  - `_prompt_filename_and_save` usa un callback que puede abrir `ConfirmModal` y otro callback después.
  - `action_close_tab` y `action_quit` pasan por `_show_dirty_modal`, `_handle_dirty_result` y `_handle_dirty_save`. Salir se vuelve a llamar a sí mismo después de cada fichero.
- **Autocompletado** (`path_completer.py`):
  - `PathSuggester` usa `Path.cwd()` y devuelve `[]` para rutas absolutas.
  - `PathInput.on_change` no se conecta, así que el índice del recorrido nunca se reinicia al escribir.
  - `_on_input_changed_from_child` calcula sugerencias y las descarta.
  - Usa `asyncio.create_task` sin guardar la referencia.
  - El valor inicial es `"./"`.
- **Textual 8**: los `BINDINGS` de la `App` siguen activos aunque haya un `ModalScreen` encima; solo se desactivan los de las pantallas inferiores.
- **Terminales**: con la codificación de teclado clásica, `Ctrl+Shift+S` llega como `ctrl+s`. Solo se distingue con el protocolo de teclado de kitty (comprobado con el parser de Textual).

Motivación: `proposal.md`. Comportamiento: `specs/tab-management` (delta) y las specs vigentes.

## Goals / Non-Goals

**Goals:**

- Todos los diálogos devuelven un valor tipado con `dismiss`, y ninguno llama a `pop_screen`.
- Los flujos de varios pasos se leen de arriba abajo, sin callbacks anidados.
- Las specs vigentes de `tab-management`, `file-explorer` y `app-configuration` siguen cumpliéndose sin cambiar sus escenarios.

**Non-Goals:**

- Cambiar los textos o la apariencia de los diálogos.
- Completar nombres de fichero (solo directorios, como hoy).

## Decisions

### D1. `ModalScreen[T]` + `dismiss`

| Modal | Resultado |
|---|---|
| `SaveDiscardCancelModal` | `ModalScreen[Literal["save", "discard", "cancel"]]` |
| `ConfirmModal` | `ModalScreen[bool]` (Esc da `False`) |
| `DeleteConfirmModal` | `ModalScreen[bool]` |
| `InfoModal` | `ModalScreen[None]` |
| `SettingsModal` | `ModalScreen[str \| None]`: valida dentro del diálogo con `parse_delimiter`. Un valor inválido muestra el aviso sin cerrar; uno válido hace `dismiss(delimiter)`; Esc o "Cancel" hacen `dismiss(None)`. |
| `FilenamePromptModal` | `ModalScreen[str \| None]`, con `initial` (texto inicial) y `root` (para el autocompletado). Enter con texto hace `dismiss(text)`; sin texto, avisa y no cierra; Esc hace `dismiss(None)`. |

- Los constructores dejan de recibir callbacks.
- La app usa `push_screen(modal, callback)` para los diálogos de un solo paso (ajustes, información) y `await self.push_screen_wait(modal)` en los flujos de D2.
- **Alternativa descartada:** mantener los callbacks con `dismiss` dentro. Seguiría obligando a anidar los flujos.

### D2. Flujos como workers secuenciales

```python
async def _save_as_flow(self, editor, *, initial: str) -> bool
    # Pide el nombre y resuelve la ruta.
    # Si el destino es otra pestaña abierta, avisa y devuelve False.
    # Si existe, no es la ruta del editor y ConfirmModal responde "No", devuelve False.
    # Si no, llama a _save_content y devuelve su resultado.

async def _resolve_unsaved(self, editor) -> bool   # True = se puede continuar
    # Abre SaveDiscardCancelModal.
    #   cancel  -> False
    #   discard -> editor.dirty = False; True
    #   save    -> guarda (o _save_as_flow si no tiene ruta) y devuelve el resultado.

async def _close_flow(self, editor):
    # Si está modificado y _resolve_unsaved da False, no hace nada.
    # Si no, tab_manager.remove_tab_for_editor(editor).

async def _quit_flow(self):
    # Para cada editor de una lista de los modificados:
    #   si _resolve_unsaved da False, vuelve sin salir.
    # Después, self.exit().
```

- `action_save_file`, `action_save_as`, `action_close_tab` y `action_quit` lanzan el flujo con `self.run_worker(..., group="dialog-flow", exclusive=True)`. Lo que se quita de cada pestaña se quita en el momento de responder, igual que hoy.
- Si no hay modificados, `action_quit` sigue llamando a `exit()` de forma síncrona y `action_close_tab` cierra directamente.
- `_show_dirty_modal`, `_handle_dirty_result`, `_handle_dirty_save` y `_prompt_filename_and_save` desaparecen.

### D3. Bloqueo de los atajos de la app con un modal abierto

`VgNotebookApp.check_action(action, parameters)` devuelve `False` para las acciones de `VgNotebookApp.BINDINGS` (y las `select_tab_N`) cuando `isinstance(self.screen, ModalScreen)`. Con eso, Textual no ejecuta el binding y lo oculta del pie de atajos.

- Las teclas que maneja el propio modal (Enter, Esc, Tab) no son bindings de la app y siguen funcionando.
- Junto con D2 (`exclusive=True`, y un único flujo porque los atajos están bloqueados), garantiza que nunca hay dos peticiones de nombre a la vez.
- **Alternativa descartada:** comprobar `self.screen` al principio de cada acción. Es más disperso y no oculta los atajos del pie.

### D4. Autocompletado relativo a la raíz

`PathSuggester(root)` y `completions(value) -> list[str]`:

1. **Separar la ruta**: `head` es la parte hasta el último `/`, incluido (vacía si no hay `/`), y `prefix` es el resto.
2. **Directorio base**: `Path(head).expanduser()`; si es relativo, `root / head`.
3. **Candidatos**: los subdirectorios de la base cuyo nombre empiece por `prefix`, ordenados sin distinguir mayúsculas y con un máximo de 50. Cada uno se devuelve como `head + nombre + "/"`, conservando lo escrito por el usuario (relativo, absoluto o con `~`).

`PathCompleterInput`:

- Al pulsar `Tab` por primera vez, guarda `completions(valor)` y muestra el primero. Cada `Tab` siguiente avanza de forma circular.
- `Input.Changed` provocado por el usuario reinicia el recorrido. Los cambios que hace el propio `Tab` se marcan con un indicador para no reiniciar.
- Todo es síncrono (`os.scandir`): se elimina `asyncio.create_task` y el `Suggester`, que no se usaba en el `Input`.

La petición de nombre empieza vacía para ficheros sin título, con el nombre como placeholder (antes empezaba con `"./"`). Para "guardar como" empieza con la ruta actual (D5).

### D5. Guardar como

- **Acceso**:
  - Binding `ctrl+shift+s` → `action_save_as` en la app, con `key_display="Ctrl+Shift+S"`. En terminales sin el protocolo de kitty no llega nunca, porque el terminal envía `ctrl+s`; no hay conflicto.
  - Nuevo `SaveAsCommandProvider` en `ui/commands.py` (comando "save as"), registrado en `COMMANDS` junto al de ajustes.
- **Petición**: `initial` es `file_path.relative_to(root)` si la ruta está dentro de la raíz, la ruta absoluta en otro caso y `""` para los ficheros sin título.
- **Solo lectura**: si `editor.is_read_only`, muestra el aviso "This file is read-only" y no abre la petición.
- **Destino igual a la ruta actual**: guarda sin pedir confirmación.
- **Registro**: tras guardar, `register_saved_path` sustituye la ruta antigua por la nueva en el registro. Reabrir el original crea una pestaña nueva.

### D6. Etiqueta de las pestañas sin título (B20)

`TabManager.update_tab_label` elimina el retorno temprano para editores sin ruta y usa `editor.display_name` + `*`. El editor de texto ya publica `DocumentStateChanged` cuando cambia su estado de modificación, también si no tiene ruta.

## Risks / Trade-offs

- [Los workers vuelven asíncronos los flujos y los tests que esperaban efectos inmediatos tras `action_close_tab()` o `action_quit()` pueden necesitar más pausas] → Los tests ya usan `pilot.pause()` y `_settle`. Si alguno necesita más pausas para el mismo comportamiento, no se considera un cambio de expectativa.
- [`check_action` también bloquea `Ctrl+Q` mientras hay un diálogo abierto] → Es lo que pide la spec (los atajos de la app no actúan) y resuelve la duda de `bugs.md`. Esc cierra el diálogo y después `Ctrl+Q` funciona.
- [`Ctrl+Shift+S` no funciona en Terminal.app ni en otros terminales clásicos] → La paleta siempre ofrece "save as" y el README lo indica.
- [Muchos tests usan `modal._callback(...)` o buscan la petición con `query_one(FilenamePromptModal)` (unos 20 sitios)] → Se migran a `app.screen.dismiss(...)` o a pulsaciones reales, con un helper compartido en `conftest.py`.
- [Etiquetas `untitled-N` que pasan a `untitled-N*` en tests y en el recorrido de `safe-file-operations`] → Es el cambio que pide la spec (B20); se actualizan esas expectativas y se anota.

## Migration Plan

No hay migración de datos. Para el usuario, lo nuevo es "save as", el `*` en las pestañas sin título y que los atajos no actúan con un diálogo abierto. Rollback: revertir los commits.
