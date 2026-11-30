# Design

## Context

- Todas las aperturas que inicia el usuario pasan por `VgNotebookApp._open_file_in_tab(path)`: explorador, apertura rápida (`OpenFileRequested`), recientes, "git changes", fichero de arranque y "edit theme". Es síncrona:
  1. si el fichero ya está abierto, activa su pestaña;
  2. si no, `_build_editor` lee el fichero (o extrae el PDF) y construye el editor, y `TabManager.add_tab` registra la ruta antes de montar.
- `_build_editor` también lo usan la restauración de sesión, `_reload_tab` (cambios en disco), la recuperación de copias de respaldo y `_restore_flow` (git). Esas rutas no cambian.
- La app ya usa workers en hilo con `call_from_thread` (`refresh_git_status`, push/pull). Los diálogos de un solo paso usan `push_screen(modal, callback)`.
- Medidas: ver proposal.md, Why. El coste de los ficheros grandes está en construir el widget, no en leer el disco.

## Goals / Non-Goals

**Goals:**
- Que la interfaz nunca se quede bloqueada extrayendo un PDF.
- Que abrir un fichero grande no congele la app por sorpresa.
- Ningún cambio de tiempos para los ficheros pequeños: los tests y flujos actuales siguen siendo síncronos.

**Non-Goals:**
- Ver proposal.md, Fuera de alcance.

## Decisions

### D1. `_open_file_in_tab` como despachador
```
_open_file_in_tab(path):
    path = path.resolve()
    if open           → focus (como hoy)
    if path in _opening → return            # pregunta o extracción en curso
    if .pdf            → _open_pdf_in_background(path)
    elif size > LARGE_FILE_BYTES → _confirm_large_file(path, size)
    else               → _open_now(path)
```
`_open_now(path)` es el cuerpo actual: `_build_editor`, `add_tab`, `_remember_disk`, `add_recent_file` y `_refresh_status`. `_add_opened_tab(path, editor)` reúne los cuatro últimos pasos para compartirlos con el PDF.

`_opening: set[Path]` contiene las rutas con una pregunta o una extracción pendiente. Es lo que hace que pedir dos veces no duplique nada (escenarios "Pedirlo dos veces").

### D2. Tamaño y pregunta
- `LARGE_FILE_BYTES = 2 * 1024 * 1024`.
- `FileManager.file_size(path) -> int | None` devuelve `None` si falla `stat`; en ese caso se abre como hoy y la lectura informa del error.
- `_confirm_large_file` añade la ruta a `_opening` y hace `push_screen(ConfirmModal(f"{name} is {size / 1_048_576:.1f} MB and may take a few seconds to open. Open it?"), callback)`. El callback la quita de `_opening` y, si la respuesta es sí, llama a `_open_now(path)`. Se reutiliza `ConfirmModal`, donde `Esc` equivale a no.

### D3. PDF en un worker en hilo
`_open_pdf_in_background(path)`:

1. Añade la ruta a `_opening` y avisa con `notify(f"Reading {name}…")`.
2. Lanza `run_worker(work, thread=True, group="pdf")`, no exclusivo: dos PDF distintos se extraen en paralelo.

`work` llama a `FileManager.extract_pdf_text(path)` y devuelve el resultado con `call_from_thread(self._finish_pdf, path, text, error)`. `error` es el `RuntimeError` (diálogo, como hoy) o el `OSError` (notificación `Cannot read …`, como hoy).

`_finish_pdf`:
- quita la ruta de `_opening`;
- si hay error, lo muestra;
- si no, y el fichero sigue sin estar abierto, crea `_create_text_editor(path, text, None, read_only=True)` y llama a `_add_opened_tab`.

Si la app se cierra durante la extracción, Textual cancela el worker; el hilo termina por su cuenta y `call_from_thread` ya no hace nada.

*Alternativa descartada:* construir el `EditorTextArea` en el hilo. Los widgets de Textual no son seguros entre hilos y el coste de 2–7 s se mantendría al montarlo.

### D4. Rutas que no cambian
La restauración de sesión, `_reload_tab`, la recuperación y `_restore_flow` siguen llamando a `_build_editor` (síncrono, sin preguntar). Abren ficheros que el usuario ya tenía abiertos o que acaba de pedir con otro diálogo.

## Risks / Trade-offs

- [Los tests de PDF que esperan la pestaña tras dos `pause()` pasan a depender de un hilo] → esperan con `await app.workers.wait_for_complete()` y `settle`. Sin `sleep`.
- [Una pestaña de PDF aparece y toma el foco segundos después, mientras el usuario escribe en otra] → es lo que pidió. El aviso `Reading …` lo anticipa.
- [Un fichero crece de 1 MB a 3 MB entre el `stat` y la lectura] → como mucho se abre sin preguntar. No es un problema.

## Migration Plan

No hace falta migrar nada.
