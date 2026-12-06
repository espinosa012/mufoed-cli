## Why

Hoy instalar `mufoed-cli` exige clonar el repositorio, tener `uv` y saber ejecutar `uv tool install --editable .`. Queremos que cualquiera pueda instalarlo como un comando de terminal más en macOS, Linux y WSL con un solo paso, y desinstalarlo igual de fácil.

## What Changes

- Nuevo `install.sh` en la raíz del repositorio (POSIX `sh`), ejecutable desde una copia local (`sh install.sh`) o descargado (`curl -LsSf …/install.sh | sh`).
  - Detecta la plataforma: macOS, Linux o WSL. Otras (Git Bash, MSYS, Cygwin) se rechazan indicando que se use WSL.
  - Si falta `uv`, ofrece instalarlo con el instalador oficial de Astral (pregunta salvo `--yes`; sin terminal y sin `--yes` aborta explicando cómo instalarlo).
  - Instala el paquete como herramienta de `uv` (`uv tool install --force --python ">=3.11"`): desde la copia local si el script está en ella; si no, desde el archivo `.tar.gz` de GitHub de la referencia pedida (`--ref`, por defecto `main`), sin necesitar `git`. `--editable` enlaza la copia local; `--from` admite otra ruta o URL.
  - Añade el directorio de ejecutables de `uv` al `PATH` (`uv tool update-shell`) salvo `--no-modify-path`.
  - Avisa de dependencias opcionales que faltan: portapapeles en Linux (`wl-copy`, `xclip` o `xsel`), `clip.exe`/`powershell.exe` en WSL, y `git`.
  - `--uninstall` quita el comando y deja intacto el directorio de configuración (lo indica). `--dry-run` muestra las órdenes sin ejecutarlas.
- `mufoed-cli --version` y `mufoed-cli --help` imprimen la versión / el uso y salen sin abrir la interfaz (hoy `--version` crearía un fichero llamado `--version`).
- README: sección de instalación con el instalador.

Fuera de alcance:
- Binarios autocontenidos (PyInstaller, Nuitka): la lectura de PDF lanza `python -I -m mufoed_cli.managers.pdf_reader` en un subproceso y las gramáticas tree-sitter son extensiones nativas; congelarlo complica mucho y `uv` ya descarga un Python gestionado si hace falta.
- Paquetes de sistema (Homebrew, `.deb`, `.rpm`) y publicación en PyPI.
- Windows nativo (sin WSL).

## Capabilities

### New Capabilities

(ninguna)

### Modified Capabilities

- `app-launch`: nuevos requisitos de instalador multiplataforma y de las opciones `--version` / `--help`.

## Impact

- Nuevos ficheros: `install.sh`, `tests/test_installer.py` (ejecuta el script con un `uv` falso en el `PATH`).
- Código: `app.py` `main()` (opciones `--version` / `--help`).
- Documentación: README y `AGENTS.md`.
- Sin dependencias nuevas.
