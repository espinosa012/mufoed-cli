## Context

El paquete ya expone el comando `mufoed-cli` (`[project.scripts]`) y el README documenta `uv tool install --editable`. La app depende de extensiones nativas (tree-sitter) y lanza un subproceso de Python para leer PDF, así que necesita un intérprete real.

## Goals / Non-Goals

**Goals:** un único script que funcione igual en macOS, Linux y WSL; reinstalable (idempotente); desinstalable; comprobable en CI sin red.

**Non-Goals:** binarios congelados, gestores de paquetes del sistema, Windows nativo.

## Decisions

1. **`uv tool install` como mecanismo.** Crea un entorno aislado por herramienta, descarga un Python ≥ 3.11 gestionado si el del sistema es más viejo y deja el ejecutable en `~/.local/bin`. Alternativas descartadas: `pipx` (requiere Python previo), PyInstaller (subproceso de PDF y extensiones nativas).
2. **POSIX `sh`, no `bash`.** `curl … | sh` es la forma habitual y en algunas distribuciones `sh` es `dash`. Sin arrays ni `[[ ]]`.
3. **Origen del paquete.** Si el directorio del script contiene un `pyproject.toml` con `name = "mufoed-cli"`, se instala desde ahí; si no (script descargado), desde `https://github.com/espinosa012/mufoed-cli/archive/<ref>.tar.gz`, que `uv` construye como distribución de código sin necesitar `git`. `--from` sustituye ambos.
4. **Detección de WSL** por `WSL_DISTRO_NAME` / `WSL_INTEROP` o `microsoft` en `/proc/version`. La plataforma sale de `uname -s`, así los tests pueden sustituir `uname` en el `PATH`.
5. **Preguntas** se leen de `/dev/tty` (con `curl | sh` la entrada estándar es el script). Sin terminal: `--yes` o abortar.
6. **Comprobable:** el script solo invoca `uv`, `uname`, `curl`/`wget` y órdenes POSIX, todas por el `PATH`; los tests ponen delante un `uv` falso que registra sus argumentos. `--dry-run` imprime `+ orden` sin ejecutar.

## Risks / Trade-offs

- Si el repositorio de GitHub no es público, la instalación remota falla → el mensaje sugiere clonar y ejecutar `sh install.sh` desde la copia.
- `uv tool update-shell` modifica el fichero de arranque del shell → se anuncia y se puede evitar con `--no-modify-path`.
