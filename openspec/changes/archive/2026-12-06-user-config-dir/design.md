## Context

Hoy tres sitios resuelven rutas contra el directorio de trabajo:
- `ConfigManager.__init__`: `Path("config.json").resolve()`.
- `BackupManager.__init__`: `Path(BACKUP_FOLDER)` con `BACKUP_FOLDER = ".mufoed-cli-backups"`.
- `ThemeLoader.__init__`: `Path.cwd() / USER_THEME_FILENAME`, que usan también `action_edit_theme` y `on_theme_selected` a través de `ThemeLoader().user_theme_path`.

`ConfigManager` carga el fichero una vez y cada setter (`csv_delimiter`, `set_column_widths`, `sidebar_width`, `set_session`, `add_recent_file`) muta `self._config` y escribe el diccionario entero con `atomic_write_text`. Con un único `config.json` compartido por todas las carpetas, una instancia que sale reescribiría con su copia antigua lo que otra guardó.

Los tests dependen de que `conftest.isolated_cwd` haga `chdir` a `tmp_path`: muchos leen `tmp_path / "config.json"`, `tmp_path / "theme.json"` o `Path.cwd() / BACKUP_FOLDER`.

## Goals / Non-Goals

**Goals:**
- Un único punto que decide el directorio de configuración, consultado en cada uso (no en la importación), para que los tests puedan redirigirlo con una variable de entorno.
- Guardados que no pisan lo que otra instancia escribió.
- Cambios mínimos en los tests existentes.

**Non-Goals:**
- Esquema tipado, límite de `column_widths`, `platformdirs`, migración automática, bloqueo de ficheros (ver proposal).

## Decisions

### 1. `managers/paths.py` con `config_dir()`
Función pura, sin Textual, leída en cada llamada:
```python
ENV_VAR = "MUFOED_CLI_CONFIG_DIR"
APP_DIR_NAME = "mufoed-cli"


def config_dir() -> Path:
    override = os.environ.get(ENV_VAR)
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / APP_DIR_NAME
    return Path.home() / ".config" / APP_DIR_NAME


def config_file() -> Path:
    return config_dir() / "config.json"


def user_theme_file() -> Path:
    return config_dir() / "theme.json"


def backup_dir() -> Path:
    return config_dir() / "backups"
```
`config_dir()` no crea nada: el directorio aparece con la primera escritura.

- *Por qué `~/.config` también en macOS y no `platformdirs`*: es una herramienta de terminal; `~/.config/mufoed-cli/theme.json` es lo que el usuario espera editar, y evita una dependencia. Lo pidió el usuario.
- *Por qué una variable propia además de XDG*: los tests y quien quiera varios perfiles pueden fijar el directorio exacto sin el sufijo `mufoed-cli`.
- XDG relativa se ignora, como dice la especificación XDG.

### 2. Crear el directorio al escribir
`atomic_write_text` escribe un temporal junto al destino, así que el directorio padre tiene que existir. `ConfigManager._save_config`, `BackupManager.write`, `action_edit_theme` y `on_theme_selected` llaman antes a `path.parent.mkdir(parents=True, exist_ok=True)`. Se hace en los llamantes (o en un pequeño helper `ensure_parent(path)` en `paths.py`) y no dentro de `atomic_write_text`, que hoy no crea directorios y cuyo contrato (`test_atomic_write.py`) no cambia. Un fallo de `mkdir` (`OSError`) sigue el camino de error que ya existe en cada uno (`_save_config` devuelve False; las copias avisan una vez).

### 3. Valores por defecto en los constructores
- `ConfigManager(config_path=None)` → `paths.config_file()`.
- `BackupManager(folder=None)` → `paths.backup_dir()`. `BACKUP_FOLDER` se mantiene como nombre (`"backups"`) para los tests que lo importan, pero `test_backups.py`/`test_autosave.py` pasan a usar `paths.backup_dir()`.
- `ThemeLoader(user_theme_path=None)` → `paths.user_theme_file()`.
Los argumentos explícitos siguen funcionando igual.

### 4. Guardado que relee: setters como "parches"
`_save_config(patch)` recibe una función que aplica el cambio a un diccionario:
1. Aplica `patch` a `self._config` (memoria).
2. Relee el fichero con la misma validación que `_load_config` (refactorizada a `_read_disk() -> dict | None`, None si no existe o es inválido).
3. Si hay contenido válido, aplica el mismo `patch` sobre él y escribe eso; si no, escribe `self._config`.
4. Tras escribir, `self._config` pasa a ser lo escrito, así esta instancia ve también lo de las otras (salvo `keybindings` y `autosave_seconds`, que solo se leen al arrancar: no cambia nada porque nadie los vuelve a consultar).

Parches por setter: `csv.delimiter = v`; `csv.column_widths[path] = widths`; `sidebar_width = v`; `sessions[root] = session`; `recent_files = [path] + [p for p in disk if p != path][:20]`. Así cada guardado toca solo su clave y la carrera se reduce a la ventana releer→escribir (milisegundos).

*Alternativa descartada*: bloqueo con `fcntl.flock` en un fichero `.lock`. Añade código específico de plataforma para un caso (dos instancias guardando el mismo milisegundo) cuyo peor resultado es perder un ajuste.

### 5. Recuperación de copias entre carpetas
`BackupManager.orphans()` ya filtra por pid vivo y las copias guardan la ruta absoluta (`path`). Con la carpeta común, `_recover_backups` funciona sin cambios desde cualquier raíz; `_recover` abre rutas fuera de la raíz igual que "open recent". Solo hay que añadir el test del escenario.

### 6. Tests: aislar el directorio de configuración
`conftest.isolated_cwd` (autouse) añade `monkeypatch.setenv("MUFOED_CLI_CONFIG_DIR", str(tmp_path))` y quita `XDG_CONFIG_HOME`. Como el directorio de configuración coincide con el cwd del test, los tests que leen `tmp_path / "config.json"` o `tmp_path / "theme.json"` siguen valiendo; solo cambian los que usan `.mufoed-cli-backups` (ahora `tmp_path / "backups"`). Los tests nuevos que comprueban que el cwd queda limpio usan otro `tmp_path` hijo como directorio de configuración, distinto del cwd. `test_isolation.py` añade una guarda: el `~/.config/mufoed-cli` real no se toca.

### 7. Ficheros antiguos
Sin migración automática (proposal). El README documenta:
```bash
mkdir -p ~/.config/mufoed-cli
mv ~/projects/mufoed-cli/config.json ~/projects/mufoed-cli/theme.json ~/.config/mufoed-cli/
```
y que `.mufoed-cli-backups/` antiguas pueden borrarse. `.gitignore` conserva sus entradas.

## Risks / Trade-offs

- [El usuario pierde de vista su configuración actual del repo al actualizar] → README con el comando de `mv`; la tarea de documentación lo incluye en la sección de configuración.
- [Dos instancias guardan el mismo ajuste a la vez] → gana la última, aceptado (Decisión 4).
- [Copias de una carpeta ofrecidas al arrancar en otra] → es lo deseado: la ruta es absoluta y el usuario decide; las de instancias vivas no se ofrecen.
- [Tests que olvidan el aislamiento escribirían en el `~/.config` real] → la variable la fija un fixture autouse y `test_isolation.py` lo vigila.
- [`HOME` sin permisos de escritura] → los guardados fallan como hoy falla un cwd de solo lectura: la app sigue con los valores en memoria.
