# Design

## Context

- El código vive en la raíz del repositorio como módulos y paquetes de nivel superior (`main.py`, `editor.py`, `editors/`, `managers/`, `editing/`, `theme/`, `ui/`).
- Los tests importan esos nombres gracias a un `sys.path.insert` en `tests/__init__.py`.
- `pyproject.toml` declara `py-modules = ["main", "editor", "theme_manager"]`, pero `theme_manager.py` está en `theme/`, así que el build no puede producir un paquete correcto.
- El tema por defecto se busca en `Path(__file__).parent.parent / "theme.json"`, es decir, en la raíz del repositorio.
- `ConfigManager` usa `Path("config.json").resolve()`, relativo al directorio de trabajo. Al menos un test (`test_settings_modal_saves_csv_delimiter`) lo sobrescribe al ejecutarse desde la raíz.
- En la máquina de desarrollo no hay `uv` ni Python ≥ 3.11, y no existe `.venv`. El estado de los tests no se ha verificado.

Motivación y alcance: ver `proposal.md`. El comportamiento que debe preservarse está en `specs/`.

## Goals / Non-Goals

**Goals:**

- Que todo el comportamiento descrito en `specs/` siga igual después del cambio. Las suites existentes son la referencia.
- Que `uv sync && uv run pytest`, `ruff check`, `ruff format --check` y `pyright` pasen en local y en CI con Python 3.11, 3.12 y 3.13.
- Diffs revisables: separar los movimientos de ficheros, el formateo automático y las correcciones manuales.

**Non-Goals:**

- Renombrar clases, cambiar APIs internas o reorganizar módulos dentro del paquete más allá de lo indicado aquí.
- Eliminar las importaciones privadas de Textual (`textual.widgets._text_area`). Se protegen con el límite superior de versión y se eliminan en `language-registry` y `scoped-themes`.
- Llegar a pyright en modo `strict`.

## Decisions

### D1. Layout `src/vg_notebook/` con movimiento mecánico

Correspondencia de ficheros (con `git mv` para conservar el historial):

| Antes | Después |
|---|---|
| `main.py` | `src/vg_notebook/app.py` |
| `editor.py` | `src/vg_notebook/editor.py` |
| `editors/csv.py` | `src/vg_notebook/editors/csv_editor.py` |
| `managers/`, `editing/`, `theme/`, `ui/` | `src/vg_notebook/<mismo nombre>/` |
| `theme.json` | `src/vg_notebook/theme/theme.json` |

Además se crean `src/vg_notebook/__init__.py` (con `__version__`) y `src/vg_notebook/__main__.py` (para `python -m vg_notebook`).

- Todos los imports pasan a ser absolutos (`from vg_notebook.editors.csv_editor import CsvEditor`). Los imports relativos ya existentes dentro de los subpaquetes (`from .loader import ...`) se mantienen.
- `editors/csv.py` se renombra a `csv_editor.py` para no compartir nombre con el módulo `csv` de la stdlib (fuente de confusión aunque las importaciones absolutas lo eviten) y para alinearlo con la documentación.
- `main.py` pasa a `app.py` porque `main` es un nombre genérico; el entry point es `vg_notebook.app:main`.
- **Alternativa descartada:** reorganizar a la vez en `widgets/`, `core/`, etc. Mezclaría un movimiento mecánico con decisiones de arquitectura que corresponden a `document-model-and-messages`.

### D2. Empaquetado con setuptools y descubrimiento en `src`

- Se mantiene `setuptools` como backend, con `[tool.setuptools.packages.find] where = ["src"]`. Se elimina `py-modules` y la lista manual `packages`.
- `theme.json` se declara en `[tool.setuptools.package-data]`. `ThemeLoader` lo resuelve como `Path(__file__).parent / "theme.json"`.
- **Alternativas descartadas:** `hatchling` o `uv_build`. Funcionarían, pero cambiar de backend no aporta nada a este change.

### D3. Python ≥ 3.11 y Textual acotado

- Se fija `requires-python = ">=3.11"`. Se conserva `StrEnum`: el lock ya resuelve pandas 3.x, que exige 3.11, y no hay motivo para soportar 3.10.
- Se fija `textual>=8,<9`. Las importaciones privadas quedan cubiertas porque la versión mayor está fija.
- **Alternativa descartada:** `class KeyEnum(str, Enum)` para mantener 3.10. Añade complejidad para una versión sin uso real.

### D4. Dependencias de desarrollo como dependency group

- `pytest`, `pytest-asyncio`, `ruff`, `pyright` y `pre-commit` se declaran en `[dependency-groups] dev` (PEP 735), que `uv sync` instala por defecto.
- Se elimina `[project.optional-dependencies] dev`.
- `uv.lock` se regenera con `uv lock`.

### D5. Ruff conservador, formateo en commit aislado

- Configuración: `target-version = "py311"`, `line-length = 100` y reglas `E`, `F`, `W`, `I`, `UP`, `B`.
- El primer `ruff format` va en un commit propio, registrado en `.git-blame-ignore-revs`.
- Los avisos que impliquen cambiar comportamiento (por ejemplo `B` sobre argumentos mutables por defecto, si los hubiera) se corrigen solo si el cambio es equivalente. Si no, se suprimen en línea con una referencia al change que los resolverá.
- **Alternativa descartada:** activar `SIM`, `RUF` o `ANN` ahora. Generaría mucho ruido en código que se va a reescribir en las fases 1 y 2.

### D6. Pyright en modo `basic` sin errores

- `[tool.pyright]` con `include = ["src", "tests"]`, `pythonVersion = "3.11"` y `typeCheckingMode = "basic"`.
- El objetivo es 0 errores. Hay errores esperables derivados del acoplamiento por `hasattr(self.app, ...)` (§4.1 del análisis). Esos se suprimen en línea con `# pyright: ignore[<regla>]  # TODO(document-model-and-messages)`, nunca de forma global.
- **Alternativa descartada:** mypy. Pyright es más rápido, infiere mejor en Textual y se integra igual en CI.

### D7. Aislamiento de tests

- `tests/conftest.py` define una fixture `autouse` que hace `monkeypatch.chdir(tmp_path)`. Así `config.json` y cualquier ruta relativa caen en un directorio temporal, y la raíz por defecto del explorador también es temporal.
- La configuración de pytest pasa a `pyproject.toml` con `testpaths = ["tests"]` y `asyncio_mode = "auto"`. Los decoradores `@pytest.mark.asyncio` existentes se pueden quedar; son compatibles.
- Se elimina `tests/__init__.py`: los tests importan el paquete instalado en modo editable por `uv sync`.
- **Alternativa descartada:** inyectar la ruta de configuración en `VgNotebookApp`. Es mejor diseño, pero cambia la API y pertenece a una fase posterior.

### D8. CI en GitHub Actions

- `.github/workflows/ci.yml` se ejecuta en `push` y `pull_request` sobre Ubuntu, con una matriz de Python 3.11, 3.12 y 3.13.
- Pasos: `astral-sh/setup-uv`, `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright` y `pytest`.
- Los tests no necesitan una terminal real (`App.run_test()` es headless). El portapapeles no existe en CI, pero `pyperclip` ya está mockeado o protegido con `PyperclipException`.

### D9. pre-commit

`.pre-commit-config.yaml` incluye:

- `ruff` y `ruff-format`.
- Los hooks básicos de `pre-commit-hooks`: `trailing-whitespace`, `end-of-file-fixer`, `check-yaml`, `check-toml`, `check-added-large-files` y `check-merge-conflict`.
- Un hook local que ejecuta `uv run pyright`.

pytest se queda fuera de pre-commit porque es demasiado lento para cada commit; lo cubre CI.

### D10. Script de lanzamiento

`vg-notebook.sh` queda en `cd "$SCRIPT_DIR"` + `exec uv run vg-notebook "$@"`. Si `uv` no está instalado, muestra un mensaje claro y sale con código ≠ 0.

El `cd` al directorio del script se mantiene para preservar el comportamiento actual de `config.json`: con el script, la configuración vive en el repositorio. Se documenta en el README.

### D11. Limpieza del repositorio

- Se sacan del índice con `git rm --cached` (sin borrarlos del disco del usuario): `__pycache__/`, `tests/__pycache__/`, `vg_notebook.egg-info/`, `.DS_Store`, `config.json` y `.idea/`. `.env` ya figura como borrado en el árbol de trabajo.
- `.gitignore` añade `config.json`, `.env`, `.env.*` (excepto `sample-files/`) y `.idea/`.

### D12. Documentación

- `README.md`:
  - Instalación y lanzamiento con `uv`.
  - Atajos reales: los de `VgNotebookApp.BINDINGS` y `EditorTextArea.BINDINGS`, con `Alt+Tab` en lugar de `Ctrl+T`.
  - Tipos de fichero soportados (Markdown, JSON, env, CSV, PDF).
  - Paleta de comandos y ajustes.
  - Estructura `src/`.
  - Comandos de desarrollo.
- `AGENTS.md`: rutas nuevas, comandos (`uv run pytest`, `uv run ruff check`, `uv run pyright`), sin cifras de tests que se desactualizan, y referencia a `openspec/` y al flujo SDD.
- `REFACTORING.md`, `THEME_REFACTORING.md` y `csv-refactor.md` se mueven con `git mv` a `docs/history/`.

### D13. Commits

Un commit por bloque, cada uno con los tests en verde:

1. Limpieza del repositorio.
2. Movimiento a `src/` con los imports actualizados.
3. Empaquetado y dependencias.
4. Configuración del tooling.
5. `ruff format`.
6. Correcciones de lint y tipos.
7. Aislamiento de tests.
8. CI.
9. Documentación.

Solo se commitea cuando el usuario lo autorice.

## Risks / Trade-offs

- [Los tests no se han ejecutado nunca en esta máquina, y puede haber fallos previos al cambio] → Primer paso de la implementación: instalar `uv`, ejecutar la suite **antes** de mover nada y registrar la línea base. Los fallos preexistentes se documentan y no se arreglan dentro de este change salvo que bloqueen.
- [El movimiento a `src/` rompe imports dinámicos o cadenas con nombres de módulo, como el `from ui.widgets import AsciiDirectoryTree` local de `tab_manager.py` o `patch("editor.pyperclip")` en tests] → Buscar con `grep` todas las cadenas de módulos (`patch(`, `import_module`, imports locales) y añadir un test de humo que importe cada módulo del paquete.
- [El tema deja de encontrarse tras moverlo y la app arranca silenciosamente con el tema por defecto, porque el loader es tolerante] → Test que verifica que `ThemeLoader().theme_path` existe y apunta al `theme.json` del paquete.
- [Pyright en modo `basic` puede dar decenas de errores por el duck typing con `self.app`] → Supresiones en línea y referenciadas (D6), con un tope razonable. Si pasan de ~30, se puede bajar temporalmente a `reportAttributeAccessIssue = "warning"` y documentarlo en el change.
- [`ruff format` genera un diff enorme que dificulta `git blame`] → Commit aislado más `.git-blame-ignore-revs`.
- [Cambia el comando de lanzamiento directo (`uv run main.py`)] → El script `vg-notebook.sh` sigue funcionando igual. Se documenta como BREAKING en el README.
- [`uv lock` necesita red y puede subir versiones de dependencias] → `uv lock` sin `--upgrade`: solo se reajusta lo que cambió en `pyproject.toml`.

## Migration Plan

1. Usuario o desarrollador: `git pull` y después `uv sync` (crea `.venv` e instala el paquete en modo editable).
2. Lanzar con `uv run vg-notebook [path]` o con `bash vg-notebook.sh [path]`.
3. El `config.json` local deja de estar versionado, pero no se borra del disco. Se sigue usando igual.
4. Rollback: revertir los commits del change en orden inverso. No hay migración de datos.

## Open Questions

- Cuando se configure el remoto: ¿activar protección de rama en `main` para exigir CI verde? No afecta a este change; se decide al ver la primera ejecución de CI.
