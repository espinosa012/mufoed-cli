# Proposal

## Why

Cada vez que se abre vg-notebook hay que volver a abrir a mano los ficheros con los que se estaba trabajando, y buscar dónde se estaba en cada uno. Para un "cuaderno" que se abre y se cierra muchas veces al día es lo que más fricción da (`notes/analisis-2026-11-27.md` §10, punto 7). Es el siguiente change de la fase 4.

## What Changes

- **Guardar la sesión al salir.** Al salir con `Ctrl+Q`, una vez resueltos los cambios sin guardar, se guarda en `config.json` la sesión de la carpeta raíz:
  - los ficheros abiertos, en orden;
  - cuál era la pestaña activa;
  - la posición del cursor de cada fichero de texto.

  Las pestañas sin nombre (`untitled-N`) no se guardan. Si se cancela la salida, no se guarda nada.
- **Restaurar la sesión al arrancar.** Al arrancar sin fichero (en la carpeta actual o con una carpeta como argumento), se reabren los ficheros de la sesión de esa raíz que sigan existiendo, en el mismo orden, con su cursor y la misma pestaña activa. Los que ya no existen se saltan sin avisar. Al arrancar con un fichero como argumento solo se abre ese.
- **Ficheros recientes.** Cada fichero que se abre, o que se guarda con nombre, pasa al principio de una lista de 20 recientes en `config.json`. El comando "open recent" de la paleta los muestra, del más reciente al más antiguo, con búsqueda difusa. Elegir uno lo abre; los que ya no existen no aparecen.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Sesión por carpeta raíz**, para que proyectos distintos no se mezclen.
- **Solo se restaura el cursor de los ficheros de texto.** Los CSV se reabren arriba, en vista de tabla, y un Markdown en vista previa se reabre como texto.
- **"open recent" no tiene atajo propio**: está en la paleta, junto a `Ctrl+O`.

### Fuera de alcance

- Guardar la sesión de forma continua o tras un cierre inesperado.
- Restaurar el desplazamiento, la selección, la vista de un CSV o la vista previa de Markdown.

## Capabilities

### New Capabilities

- `session`: sesión por carpeta y ficheros recientes.

### Modified Capabilities

_Ninguna._

## Impact

- **Código**:
  - `ConfigManager`: `session_for` / `set_session` y `recent_files` / `add_recent_file`, validados al leer `config.json`;
  - `TabManager.add_tab_async`;
  - `app.py`: `_build_editor`, guardado en `action_quit` / `_quit_flow`, restauración en `on_mount` y registro de recientes;
  - `ui/commands.py`: `recent_files_provider` y el comando "open recent".
- **Tests**: un fichero nuevo, `tests/test_session.py`.
