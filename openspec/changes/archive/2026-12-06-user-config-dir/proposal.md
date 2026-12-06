## Why

`mufoed-cli` ya se instala como comando global (`uv tool install --editable .`) y se lanza desde cualquier carpeta, pero la app guarda su estado en el directorio de trabajo: `config.json` (ajustes, sesiones, recientes, atajos), `.mufoed-cli-backups/` y el `theme.json` del usuario. Cada proyecto donde se abre el editor acaba con esos ficheros, y la configuración cambia según desde dónde se lance. Es el hallazgo §4.8 del análisis (`notes/analisis-2026-11-27.md`: "La configuración depende del directorio de trabajo"), y el §4.7 dejó pendiente el mismo problema para `theme.json`.

## What Changes

- **BREAKING**: `config.json`, el `theme.json` del usuario y las copias de respaldo pasan a un directorio de configuración por usuario: `$MUFOED_CLI_CONFIG_DIR` si está definida; si no, `$XDG_CONFIG_HOME/mufoed-cli`; si no, `~/.config/mufoed-cli` (también en macOS). Las copias van en `backups/` dentro de ese directorio.
- La app MUST NOT crear ni modificar ficheros en el directorio de trabajo salvo los que el usuario edite, cree o borre. La raíz del explorador sigue siendo el directorio de trabajo (o la ruta del argumento).
- Un `config.json` o `theme.json` en el directorio de trabajo deja de leerse. No hay migración automática: `config.json` es un nombre común en otros proyectos y copiarlo a ciegas podría importar el fichero de otro programa. El README explica cómo mover los ficheros antiguos a mano.
- Como varias instancias lanzadas en carpetas distintas comparten ahora un mismo `config.json`, cada guardado SHALL releer el fichero y aplicar solo el ajuste que cambia, para no borrar lo que otra instancia guardó (por ejemplo, la sesión de otra carpeta).
- El comando "edit theme" abre el `theme.json` del directorio de configuración, y su descripción en la paleta deja de decir `./theme.json`.
- Las copias de respaldo de otra instancia que ya no está activa se ofrecen al arrancar en cualquier carpeta, porque ya no dependen de ella (las rutas guardadas son absolutas).

Fuera de alcance:
- Esquema tipado (dataclass) de la configuración y el crecimiento sin límite de `csv.column_widths` (también en §4.8).
- Usar `platformdirs` o `~/Library/Application Support` en macOS.
- Cambiar `mufoed-cli.sh` (sigue entrando en el repositorio, que pasa a ser solo la raíz del explorador).
- Bloqueo entre instancias más allá de releer antes de guardar (dos guardados simultáneos del mismo ajuste: gana el último).

## Capabilities

### New Capabilities

(ninguna)

### Modified Capabilities

- `app-configuration`: el requisito "Fichero de configuración" pasa al directorio de configuración del usuario; nuevo requisito de guardado que conserva lo escrito por otras instancias.
- `app-launch`: nuevo requisito: lanzar la app en una carpeta no deja ficheros propios en ella.
- `file-sync`: las copias de respaldo pasan a `backups/` en el directorio de configuración y se recuperan arranque donde arranque.
- `theming`: el `theme.json` del usuario, "edit theme" y "select theme" usan el directorio de configuración.

## Impact

- Código: `managers/config_manager.py` (ruta por defecto, guardado que relee), nuevo módulo de rutas (p. ej. `managers/paths.py` con `config_dir()`), `managers/backup_manager.py` (`BACKUP_FOLDER`), `theme/loader.py` (`user_theme_path` por defecto), `ui/commands.py` (texto de "edit theme").
- Tests: `tests/conftest.py` fija `MUFOED_CLI_CONFIG_DIR` en un directorio temporal; los tests que leen `./config.json`, `./theme.json` o `.mufoed-cli-backups` en `tmp_path` se ajustan; nuevos tests de resolución de rutas, de no escribir en el cwd y de guardado concurrente.
- Documentación: README (configuración, temas, copias, cómo mover los ficheros antiguos) y `AGENTS.md`.
- Sin dependencias nuevas.
