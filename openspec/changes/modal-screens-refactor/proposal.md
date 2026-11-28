# Proposal

## Why

Los diálogos de la aplicación siguen un patrón frágil: cada modal recibe un callback, llama a `app.pop_screen()` a mano y la app encadena los flujos (cerrar → preguntar → pedir nombre → confirmar sobrescritura → cerrar o salir) con callbacks anidados. Ese patrón ya ha producido dos bugs (B3 y B19, corregidos en `safe-file-operations`). Además:

- **B4**: la petición de nombre de fichero no es un diálogo modal, sino un `Container` montado sobre la pantalla. No retiene el foco, los atajos de la app siguen activos mientras está abierta y `Ctrl+S` dos veces abre dos peticiones.
- **B5**: el autocompletado de rutas sugiere relativo al directorio de trabajo, pero el fichero se guarda relativo a la raíz del explorador. Tampoco completa rutas absolutas, no reinicia el ciclo al escribir y lanza tareas `asyncio.create_task` sin referencia.
- **B20**: las pestañas sin título nunca muestran `*` aunque tengan contenido, lo que incumple "Indicador de cambios sin guardar".
- No existe "Guardar como" para ficheros que ya tienen ruta (`notes/tasklist.md` #12).

Es el segundo change de la fase 2 de `notes/analisis-2026-11-27.md` (§4.4, B4, B5, B20). Se apoya en el contrato `EditableDocument` de `document-model-and-messages`.

## What Changes

- **Modales idiomáticos de Textual**: todos los diálogos pasan a ser `ModalScreen[T]` que devuelven su resultado con `dismiss(...)`:
  - guardar, descartar o cancelar;
  - confirmar;
  - confirmar el borrado;
  - información;
  - ajustes;
  - petición de nombre.

  La app los abre con `push_screen(..., callback)` o, en los flujos de varios pasos, con `await push_screen_wait(...)` dentro de un worker.
- **Flujos lineales**: "guardar con nombre", "cerrar con cambios" y "salir con cambios" pasan a ser funciones `async` secuenciales. Salir recorre una lista de los ficheros modificados preguntando por cada uno; cancelar en cualquier paso detiene el flujo sin tocar nada.
- **Petición de nombre modal (B4)**: es un diálogo de verdad, que retiene el foco y bloquea los atajos de la app mientras está abierto. Nunca hay dos a la vez.
- **Autocompletado de rutas (B5)**:
  - `Tab` completa directorios relativos a la raíz del explorador, y también rutas absolutas y con `~`.
  - Pulsar `Tab` varias veces recorre las coincidencias, y escribir reinicia el recorrido.
  - Sin tareas sueltas.
- **Guardar como (nuevo)**:
  - Guarda la pestaña actual con otro nombre o ruta, también si ya tiene una. Se accede con `Ctrl+Shift+S`, en terminales que lo distinguen de `Ctrl+S`, y siempre con el comando "save as" de la paleta.
  - La petición se rellena con la ruta actual.
  - Aplica las mismas reglas que guardar un fichero sin título: confirmar si el destino existe, rechazar un destino abierto en otra pestaña y añadir `.md` si falta la extensión.
  - La pestaña pasa a apuntar al fichero nuevo y el original no se modifica.
- **Asterisco en ficheros sin título (B20)**: una pestaña sin título con contenido muestra `untitled-N*`.

### Fuera de alcance

- Cambios en el contenido o el texto de los diálogos, salvo lo necesario para "Guardar como".
- Autocompletar nombres de fichero (no solo directorios), una vista de árbol en la petición de nombre o el historial de rutas.
- Teclado del editor: Escape, Shift+RePág y AvPág (`editor-keyboard-ux`).
- Guardar como de ficheros de solo lectura (PDF): sigue avisando de que es de solo lectura.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `tab-management`:
  - "Indicador de cambios sin guardar" cubre las pestañas sin título.
  - Se añaden "Guardar como", "Petición de nombre modal" y "Autocompletado de rutas al guardar".

## Impact

- **Código**:
  - `src/vg_notebook/ui/modals/*`: todos los modales, más `path_completer.py`.
  - `src/vg_notebook/app.py`: flujos de guardar, cerrar, salir, ajustes y borrado.
  - `src/vg_notebook/managers/tab_manager.py`: etiqueta de las pestañas sin título.
  - `src/vg_notebook/ui/commands.py`: comando "save as".
- **Tests**: los tests que llaman a `modal._callback(...)` o buscan la petición de nombre con `app.query_one(FilenamePromptModal)` se migran a `app.screen` y a la nueva API (`dismiss` o pulsaciones reales). Sus expectativas no cambian, salvo las etiquetas de las pestañas sin título con contenido, que ahora llevan `*` (B20).
- **Dependencias**: ninguna.
