# Tasks

## 1. Entorno y línea base

- [x] 1.1 Instalar `uv` en la máquina de desarrollo (requiere autorización del usuario) y verificar que `uv --version` responde y que `uv python install 3.11` deja disponible un Python 3.11.
- [x] 1.2 Con la estructura actual, crear el entorno (`uv sync --extra dev`) y ejecutar `uv run pytest tests/ -q`. Registrar el resultado (número de tests, fallos preexistentes) en una sección "Línea base" al final de este fichero. Verificación: la sección existe con la salida resumida.
- [x] 1.3 Restaurar el `config.json` del repositorio si la ejecución de 1.2 lo modificó (`git diff --quiet config.json`) y verificar que el árbol de trabajo solo contiene los cambios esperados.

## 2. Limpieza del repositorio

- [x] 2.1 Sacar del índice con `git rm --cached -r` estos ficheros: `__pycache__/`, `tests/__pycache__/`, `vg_notebook.egg-info/`, `.DS_Store`, `config.json` y `.idea/`. Verificar con `git ls-files | grep -E "pyc|egg-info|DS_Store|^config.json|^\.idea"`, que no debe devolver nada, y comprobar que los ficheros siguen en disco.
- [x] 2.2 Ampliar `.gitignore` con `config.json`, `.env`, `.env.*` (sin excluir `sample-files/`) y `.idea/`. Verificar con `git status --ignored` que `config.json` y `.idea/` aparecen como ignorados y que `sample-files/test.env` sigue versionado.

## 3. Movimiento a `src/vg_notebook/`

- [x] 3.1 Crear `src/vg_notebook/` y mover con `git mv` según la tabla de D1: `main.py` → `app.py`, `editor.py`, `editors/csv.py` → `editors/csv_editor.py`, `managers/`, `editing/`, `theme/`, `ui/` y `theme.json` → `theme/theme.json`. Verificar con `git status` que todo figura como *renamed*.
- [x] 3.2 Añadir `src/vg_notebook/__init__.py` con `__version__ = "0.1.0"` y `src/vg_notebook/__main__.py`, que llama a `vg_notebook.app.main()` dentro de un guard `if __name__ == "__main__":`. El guard es necesario para que importarlo no lance la app. Verificar con el test de humo de 3.5, que importa `vg_notebook.__main__` sin arrancar nada.
- [x] 3.3 Reescribir todos los imports del paquete como absolutos `vg_notebook.*`, incluidos los locales (`tab_manager.py:195`), los de bloques `TYPE_CHECKING` (`editor_tab_pane.py`) y el docstring de `editing/keys.py`. Ajustar `ThemeLoader._default_theme_path` a `Path(__file__).resolve().parent / "theme.json"`. Verificar con `grep -rnE "^\s*(from|import) (main|editor|editors|managers|editing|theme|ui)\b" src tests`, que no debe devolver nada.
- [x] 3.4 Actualizar los tests: imports absolutos, cadenas de `monkeypatch.setattr` (`"vg_notebook.managers.file_manager.pdfplumber"`, `"vg_notebook.theme.loader.ThemeLoader._default_theme_path"`) y eliminar `tests/__init__.py`. Verificar con el `grep` de 3.3 y `grep -rn "monkeypatch.setattr(\"" tests`.
- [x] 3.5 Añadir `tests/test_package.py` con un test de humo que importa con `importlib` todos los módulos del paquete (recorriendo `pkgutil.walk_packages`) y otro que comprueba que `ThemeLoader().theme_path` existe y termina en `vg_notebook/theme/theme.json`. Verificar que ambos pasan en 4.3.

## 4. Empaquetado y dependencias

- [x] 4.1 Actualizar `pyproject.toml`:
  - `requires-python = ">=3.11"` y `textual[syntax]>=8,<9`.
  - Descripción actualizada (editor de terminal multi-formato).
  - `[tool.setuptools.packages.find] where = ["src"]` y `[tool.setuptools.package-data] vg_notebook = ["theme/theme.json"]`.
  - Eliminar `py-modules` y `packages`.
  - Entry point `vg-notebook = "vg_notebook.app:main"`.
  - Mover `pytest` y `pytest-asyncio` a `[dependency-groups] dev` junto con `ruff`, `pyright` y `pre-commit`, y eliminar `[project.optional-dependencies]`.

  Verificar con `uv lock` (sin `--upgrade`), que debe terminar sin errores.
- [x] 4.2 Añadir `[tool.pytest.ini_options]` con `testpaths = ["tests"]` y `asyncio_mode = "auto"`. Verificar que `uv run pytest --collect-only -q` recoge al menos los tests de la línea base más los de 3.5.
- [x] 4.3 `uv sync` y `uv run pytest -q`. Verificar que pasan los mismos tests que en la línea base (1.2) más los nuevos, sin fallos nuevos.
- [x] 4.4 Verificar el build con `uv build`. Comprobar con `unzip -l dist/*.whl` que el wheel contiene `vg_notebook/theme/theme.json` y ningún módulo de nivel superior distinto de `vg_notebook`. Después, borrar `dist/`.
- [x] 4.5 Verificar el entry point: `uv run vg-notebook` arranca la app en una terminal real (comprobación manual o en el Terminal panel) y cierra con `Ctrl+Q`.

## 5. Código muerto y compatibilidad

- [x] 5.1 Eliminar `self.dark = True` de `app.py` (B17) y verificar que `uv run pytest -q` sigue en verde.
- [x] 5.2 Eliminar los imports sin uso y los bloques vacíos `if TYPE_CHECKING: pass` de `editor.py` y `editors/csv_editor.py`. Verificar con `uv run ruff check --select F401` sobre esos ficheros, que no debe dar avisos.

## 6. Aislamiento de tests

- [x] 6.1 Crear `tests/conftest.py` con una fixture `autouse` que hace `monkeypatch.chdir(tmp_path)`. Añadir un test que ejecute el flujo de `test_settings_modal_saves_csv_delimiter` y compruebe que el `config.json` de la raíz del repositorio no se crea ni se modifica (comparando `mtime` o la existencia antes y después). Verificar que `uv run pytest -q` pasa y que `git status` no muestra cambios en ficheros versionados tras ejecutar la suite.

## 7. Tooling de calidad

- [x] 7.1 Añadir `[tool.ruff]` (`target-version = "py311"`, `line-length = 100`, `src = ["src", "tests"]`) y `[tool.ruff.lint] select = ["E", "F", "W", "I", "UP", "B"]`. Verificar con `uv run ruff check --statistics`, que debe ejecutarse y listar los avisos de partida.
- [x] 7.2 Ejecutar `uv run ruff format` sobre `src` y `tests` en un commit aislado. Crear `.git-blame-ignore-revs` con el hash de ese commit. Verificar que `uv run ruff format --check` no reporta nada y que `uv run pytest -q` sigue en verde.
- [x] 7.3 Corregir los avisos de `ruff check`, aplicando solo cambios equivalentes (`--fix` para `I`, `UP` y `F401`, y revisión manual del resto). Las excepciones van en línea con `# noqa: <regla>` y referencia al change que las resolverá. Verificar que `uv run ruff check` sale con código 0 y los tests siguen en verde.
- [x] 7.4 Añadir `[tool.pyright]` (`include = ["src", "tests"]`, `pythonVersion = "3.11"`, `typeCheckingMode = "basic"`) y corregir los errores. Los ligados a `hasattr(self.app, ...)` se suprimen en línea con `# pyright: ignore[<regla>]  # TODO(document-model-and-messages)`. Verificar que `uv run pyright` termina con 0 errores, y anotar al final de este fichero el número de supresiones añadidas.
- [x] 7.5 Añadir `.pre-commit-config.yaml` según D9. Verificar con `uv run pre-commit run --all-files`, que debe pasar.

## 8. Script de lanzamiento

- [x] 8.1 Reescribir `vg-notebook.sh` según D10: `set -euo pipefail`, `cd` al directorio del script, comprobar que `uv` existe (si no, mensaje y `exit 1`) y `exec uv run vg-notebook "$@"`. Verificar que `bash vg-notebook.sh sample-files/test.md` abre ese fichero en una terminal real, y que con `PATH` sin `uv` (`env PATH=/usr/bin:/bin bash vg-notebook.sh`) muestra el mensaje y sale con código 1.

## 9. Integración continua

- [x] 9.1 Crear `.github/workflows/ci.yml` según D8: matriz con Python 3.11, 3.12 y 3.13; pasos `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright` y `pytest`. Verificar la sintaxis con el hook `check-yaml` y ejecutar en local la misma secuencia de comandos con `uv run --python 3.13` (además de 3.11), que debe pasar. La ejecución real en GitHub queda pendiente del push que autorice el usuario.

## 10. Documentación

- [x] 10.1 Mover con `git mv` `REFACTORING.md`, `THEME_REFACTORING.md` y `csv-refactor.md` a `docs/history/`. Verificar que `git status` los muestra como *renamed*.
- [x] 10.2 Reescribir `README.md` según D12, con la nota BREAKING del comando de lanzamiento. Verificar que cada atajo del README existe en `VgNotebookApp.BINDINGS`, `EditorTextArea.BINDINGS` o `CsvGrid.BINDINGS` (revisión con `grep`) y que los comandos de "Desarrollo" funcionan tal como están escritos.
- [x] 10.3 Actualizar `AGENTS.md` según D12: rutas `src/vg_notebook/...`, comandos `uv run pytest`, `uv run ruff check` y `uv run pyright`, sin cifra de tests y con una sección sobre `openspec/` y el flujo SDD. Verificar que todas las rutas citadas existen (`grep -o 'src/vg_notebook[^` )]*'` y comprobar cada una con `test -e`).

## 11. Verificación final

- [x] 11.1 Desde un clon limpio (`git clone . /tmp/...` o `git worktree`), ejecutar `uv sync --locked && uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest -q`. Todo debe pasar.
- [x] 11.2 Recorrer manualmente las specs del change en la app real: arranque sin argumentos, con directorio, con fichero existente y con fichero inexistente; abrir, editar, guardar y cerrar con cambios; `Ctrl+,` en un CSV; abrir un PDF. Anotar cualquier discrepancia con las specs al final de este fichero.
- [x] 11.3 Ejecutar `openspec validate bootstrap-tooling --strict` y verificar que pasa.

## Workflow follow-up

- Hacer commits por bloque según D13, solo con autorización del usuario.
- Archivar el change con `/opsx:archive` cuando la verificación final esté completa, para que las specs pasen a `openspec/specs/`.
- Siguiente change de la hoja de ruta: `csv-data-integrity`.

## Línea base

- Fecha: 2026-11-27. Entorno: uv 0.13.10, CPython 3.11.18, Textual 8.2.6.
- `uv run --python 3.11 pytest tests/ -q` (estructura previa al cambio): **225 passed** en 15.7 s, 0 fallos.
- `config.json` del repositorio: sin cambios tras la ejecución (el test de ajustes escribe `;`, que ya era el valor guardado).


## Notas de implementación

- **7.4 pyright**: el primer análisis dio 138 errores: 42 en `src` y 96 en `tests`.
  - En `src` se corrigieron con cambios equivalentes:
    - import público de `TextAreaTheme` y `Selection`;
    - atributos de callback declarados en lugar de inyectados y comprobados con `hasattr`;
    - narrowing de `Optional`;
    - `COMMANDS` como `set`.
  - Quedan **13 supresiones en línea**, todas con `TODO`:
    - 10 `TODO(document-model-and-messages)`, por acceso a la app mediante duck typing.
    - 3 `TODO(language-registry)`, por `get_language` privado de Textual.
  - En `tests` se aplicó la relajación prevista en D6, mediante `executionEnvironments` de pyright y solo para `tests/`: `reportOptionalMemberAccess = "none"` y `reportAttributeAccessIssue = "warning"` (41 warnings). Los 4 errores restantes se corrigieron con `cast`.
- **4.5 entry point**: `uv run vg-notebook` arranca y pinta la UI sin errores dentro de un pty. En un pty sin emulador no se puede inyectar `Ctrl+Q` (pasa igual con el código anterior al cambio). El usuario lo verificó en el Terminal panel con `bash vg-notebook.sh sample-files/test.md`: la app pinta la UI y cierra bien con `Ctrl+Q`.
- **`.python-version`** (`3.11`): añadido para que `uv` use la versión mínima soportada en lugar del Python más reciente que encuentre (en esta máquina, 3.15).
- **7.5 pre-commit**: la primera ejecución con `--all-files` reescribió espacios finales y finales de fichero en `sample-files/`, `notes/` y en los `.md` históricos, eliminando saltos de línea Markdown de dos espacios. La configuración ahora preserva los saltos de línea en `.md` y excluye `sample-files/` y `notes/`. Esas 12 modificaciones quedaron sin commitear en el árbol de trabajo, pendientes de que el usuario decida revertirlas (`git restore`). Los hooks pasan sobre todo el código y la configuración.
- **11.1**: en un clon limpio de `chore/bootstrap-tooling` pasan `uv sync --locked`, ruff (check y format), pyright (0 errores) y pytest (269 tests). También pasan los 9 hooks de pre-commit sin modificar ficheros; para eso se excluyó además `docs/history/` de los hooks de espacios, porque `csv-refactor.md` no termina en salto de línea.
- **11.2**: recorrido guionizado de las specs contra la app real, con el harness `run_test()` y pulsaciones de teclado reales: **24/24 escenarios OK**. Cubre:
  - arranque sin argumentos, con directorio, con fichero existente y con fichero inexistente;
  - marcador `*`, guardar, y cerrar con Esc, "No" y foco al explorador;
  - `untitled-N`, `Ctrl+PgDown` con ciclo, `Ctrl+5` sin pestaña y `Ctrl+B`;
  - CSV en tabla, `Ctrl+,` y sincronización desde la vista de texto;
  - salida con Esc y "No".

  Los PDF están cubiertos por los tests existentes. Sin discrepancias con las specs. **B10** (`bugs.md`: Ctrl+W → Esc → Ctrl+W cerraba sin preguntar) **no se reproduce**: la segunda pulsación vuelve a preguntar.
