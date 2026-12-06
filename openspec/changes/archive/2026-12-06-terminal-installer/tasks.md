## 1. Comando

- [x] 1.1 `main()`: `--version` / `--help` / `-h` imprimen y salen sin arrancar la app. Verificación: tests en `tests/test_main.py`.

## 2. Instalador

- [x] 2.1 `install.sh` (POSIX sh): opciones `--uninstall`, `--yes`, `--dry-run`, `--ref`, `--from`, `--editable`, `--no-modify-path`, `--help`; detección de plataforma y WSL; instalación de `uv` con confirmación; origen local o remoto; avisos de portapapeles y `git`. Verificación: `sh -n install.sh` y `dash -n` si está.
- [x] 2.2 `tests/test_installer.py` con un `uv` y un `uname` falsos en el `PATH` para los escenarios del delta de `app-launch`. Verificación: el test pasa.
- [x] 2.3 Prueba manual: `sh install.sh` con `UV_TOOL_DIR` / `UV_TOOL_BIN_DIR` temporales instala el comando y `mufoed-cli --version` responde; `--uninstall` lo quita.

## 3. Documentación

- [x] 3.1 README (Instalación) y `AGENTS.md`. Verificación: lectura.
