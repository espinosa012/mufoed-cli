# Proposal

## Why

Abrir ciertos ficheros congela la interfaz durante segundos, sin aviso y sin que se pueda hacer nada mientras tanto. Medido con la app real (`_open_file_in_tab` hasta que la pestaña está montada):

| Fichero | Tiempo bloqueado |
|---|---|
| PDF de 100 páginas | 3,7 s (2,6 s extrayendo el texto) |
| Markdown de 1 / 5 / 20 MB | 0,8 / 2,8 / 10,7 s |
| CSV de 9 MB (200 000 filas) | 9,8 s |

§4.9 del análisis (`notes/analisis-2026-11-27.md`) atribuía el problema a la lectura del disco, pero las mediciones lo desmienten: leer 20 MB cuesta 6 ms. El tiempo se va en dos sitios:
- **La extracción del PDF**, una función pura que se puede sacar del hilo de la interfaz.
- **La construcción del widget**: `TextArea` cuesta unos 0,3 s por MB incluso sin resaltado, y la tabla del CSV rellena todas las filas. Esto ocurre en el hilo de la interfaz y no se puede mover.

## What Changes

- **PDF en segundo plano.** El texto de un PDF se extrae en un proceso aparte, lanzado desde un worker:
  - aparece el aviso `Reading <nombre>…` y la interfaz sigue respondiendo;
  - al terminar, se abre la pestaña de solo lectura como hasta ahora;
  - un PDF cifrado o ilegible sigue mostrando el diálogo informativo;
  - pedir de nuevo el mismo PDF mientras se extrae no lanza otra extracción.
- **Aviso antes de abrir ficheros grandes.** Un fichero de texto o CSV de más de 2 MB pide confirmación antes de abrirse, por ejemplo `big.md is 5.0 MB and may take a few seconds to open. Open it?`. `No` o `Esc` no abren nada. Se aplica al abrir desde el explorador, la apertura rápida, los recientes, "git changes" y el fichero pasado al arrancar.
- **Sin cambios para el resto.** Los ficheros pequeños se abren igual que ahora, de forma inmediata. Tampoco cambian las aperturas que no inicia el usuario en ese momento: restaurar la sesión, recargar tras un cambio en disco, recuperar copias de respaldo y restaurar versiones de git.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Este cambio va antes que §4.8** (configuración en el directorio del usuario). `bootstrap-tooling` decidió de forma explícita mantener `config.json` en el directorio de trabajo, y el script de lanzamiento depende de ello. Revertirlo debe decidirlo el usuario.
- **Confirmar en lugar de cargar en segundo plano los ficheros grandes.** El coste está en el widget, que Textual construye en el hilo de la interfaz. Un hilo no lo evitaría; avisar antes, sí.
- **El umbral es de 2 MB**: un Markdown de 1 MB tarda menos de un segundo.
- **Los PDF no piden confirmación.** Su tamaño en disco no indica cuánto texto contienen, y la extracción ya no bloquea.

### Fuera de alcance

- Hacer más rápidos `TextArea` o la tabla CSV: carga perezosa de filas o desactivar el resaltado en ficheros grandes.
- Mostrar el progreso de la extracción página a página.
- Extraer en segundo plano los PDF de la sesión restaurada.
- §4.8, la configuración en el directorio del usuario: queda pendiente de que lo decida el usuario.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `text-editing`: el PDF se extrae en segundo plano, con aviso y sin extracciones duplicadas.
- `tab-management`: los ficheros de texto y CSV de más de 2 MB piden confirmación antes de abrirse.

## Impact

- **Código**:
  - `app.py`: `_open_file_in_tab` confirma los ficheros grandes y lleva los PDF a un worker en hilo, que lanza el proceso lector; nuevo `_opening` (rutas pendientes); `LARGE_FILE_BYTES`;
  - `managers/file_manager.py`: `file_size(path)`, `extract_pdf_text_in_process` y `FileManager.extract_pdf_text_isolated`;
  - `managers/pdf_reader.py` (nuevo): el lector que se ejecuta como proceso aparte.
- **Tests**: `tests/test_large_files.py` (nuevo); los tests que abren PDF esperan a que termine el worker (`test_main.py`, `test_modal_screens.py`).
- **Documentación**: README, AGENTS.md y §4.9 del análisis.
