## 1. Directorio de configuración

- [x] 1.1 Crear `src/mufoed_cli/managers/paths.py` (sin Textual) con `config_dir()`, `config_file()`, `user_theme_file()`, `backup_dir()` y `ensure_parent(path)` según la Decisión 1. Verificación: `tests/test_config_paths.py` cubre `MUFOED_CLI_CONFIG_DIR` (gana a XDG, admite `~`), `XDG_CONFIG_HOME` absoluta, XDG relativa → `~/.config/mufoed-cli`, variables vacías, y que `config_dir()` no crea nada.
- [x] 1.2 `tests/conftest.py`: `isolated_cwd` fija `MUFOED_CLI_CONFIG_DIR` = `tmp_path` y borra `XDG_CONFIG_HOME`. Verificación: `uv run pytest` sigue en verde antes de tocar nada más.
- [x] 1.3 `tests/test_isolation.py`: guarda que `paths.config_dir()` está dentro de `tmp_path` y que el `~/.config/mufoed-cli` real no cambia al guardar ajustes. Verificación: el test pasa.

## 2. Configuración

- [x] 2.1 `ConfigManager`: ruta por defecto `paths.config_file()` y `ensure_parent` antes de escribir. Verificación: test "Primer ajuste" con el directorio de configuración en un subdirectorio que no existe; test de que un `config.json` en el cwd se ignora y no cambia.
- [x] 2.2 Refactorizar `_load_config` en `_read_disk()` + valores por defecto, y convertir `_save_config` en guardado con parche que relee el disco (Decisión 4) para `csv_delimiter`, `set_column_widths`, `sidebar_width`, `set_session` y `add_recent_file`. Verificación: tests con dos `ConfigManager` sobre el mismo fichero para los escenarios "Sesiones de dos carpetas", "Ajuste de otra instancia" y "Recientes de dos instancias", y uno con el fichero en disco corrupto (se guarda desde memoria).
- [x] 2.3 Test de app: cambiar el ancho de la barra lateral lanzando en una carpeta y comprobarlo al lanzar en otra ("Misma configuración en cualquier carpeta"). Verificación: el test pasa.

## 3. Copias de respaldo

- [x] 3.1 `BackupManager`: carpeta por defecto `paths.backup_dir()` (`BACKUP_FOLDER = "backups"`), `ensure_parent` en `write`. Actualizar `tests/test_backups.py` y `tests/test_autosave.py` para usar `paths.backup_dir()`. Verificación: ambos ficheros de test en verde y el cwd no contiene `.mufoed-cli-backups`.
- [x] 3.2 Test "Recuperar desde otra carpeta": copia huérfana de `~a/plan.md` (pid muerto) y arranque con raíz en otra carpeta; aceptar abre `plan.md` como sin guardar. Verificación: el test pasa.

## 4. Tema del usuario

- [x] 4.1 `ThemeLoader`: `user_theme_path` por defecto `paths.user_theme_file()`; `action_edit_theme` y `on_theme_selected` crean el directorio antes de escribir. Verificación: tests de "edit theme" y "select theme" con el directorio de configuración aún inexistente, y test de que un `theme.json` en el cwd con `{"base": "harbor"}` se ignora.
- [x] 4.2 `ui/commands.py`: la ayuda de "edit theme" deja de decir `./theme.json` (p. ej. "Open your theme.json to change the colour palette"). Verificación: `grep -rn "./theme.json" src/` sin resultados.

## 5. Carpeta de trabajo limpia

- [x] 5.1 Test de extremo a extremo del escenario "Sesión sin cambios": directorio de configuración distinto del cwd; abrir `notas.md`, cambiar el ancho de la barra lateral, escribir sin guardar, `backup_unsaved()`, salir con `Ctrl+Q` descartando; el listado (nombres, tamaños y mtimes) del cwd es idéntico al inicial. Verificación: el test pasa.
- [x] 5.2 Prueba manual con el comando global: `cd` a una carpeta temporal, `mufoed-cli`, cambiar un ajuste y salir; `ls -A` no muestra `config.json` ni `.mufoed-cli-backups`, y `~/.config/mufoed-cli/config.json` tiene el ajuste.

## 6. Documentación

- [x] 6.1 README: secciones de configuración, temas y copias de respaldo apuntan a `~/.config/mufoed-cli/` (con `XDG_CONFIG_HOME` y `MUFOED_CLI_CONFIG_DIR`); instalación global con `uv tool install --editable .`; cómo mover `config.json` y `theme.json` antiguos del repositorio. Verificación: `grep -n "working directory" README.md` no se refiere ya a `config.json`, `theme.json` ni copias.
- [x] 6.2 `AGENTS.md`: secciones Config, Backups, Theme system y Testing (conftest fija `MUFOED_CLI_CONFIG_DIR`). Verificación: `grep -n "\./theme.json\|config.json in the current working directory\|mufoed-cli-backups" AGENTS.md` sin resultados obsoletos.
- [x] 6.3 `notes/analisis-2026-11-27.md`: marcar §4.8 como resuelto en parte (ubicación) por `user-config-dir`. Verificación: revisión del texto.

## 7. Verificación final

- [x] 7.1 `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` y `uv run pyright` (0 errores) en verde; `openspec validate user-config-dir` sin errores.
