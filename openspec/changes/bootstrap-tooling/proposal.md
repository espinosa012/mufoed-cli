# Proposal

## Why

Antes de corregir los bugs de integridad de datos (CSV, operaciones de fichero) y de refactorizar la arquitectura, necesitamos dos cosas: un contrato escrito del comportamiento actual que hay que preservar, y una red de seguridad que avise si algo se rompe. Hoy faltan ambas:

- No hay specs, ni lint, ni type-check, ni CI.
- El paquete no se puede construir.
- La app no arranca con la versión mínima de Python que declara.
- El repositorio versiona artefactos generados y datos personales.

Este cambio es la fase 0 de `notes/analisis-2026-11-27.md` (§11) y aborda los hallazgos de §8 y §9, además de B16 y B17.

## What Changes

- **Specs base**: se documenta como capacidades OpenSpec el comportamiento actual que funciona correctamente y que debe preservarse. El comportamiento con bugs conocidos (C1–C8, B1–B15) **no** se codifica; se especificará en los cambios que lo corrijan.
- **BREAKING — layout `src/vg_notebook/`**: todo el código pasa a un único paquete `vg_notebook` con imports absolutos. El entry point pasa a ser `vg_notebook.app:main`. Ya no existen los módulos de nivel superior `main`, `editor`, `ui`, `theme`, `managers`, `editing` ni `editors`, y `uv run main.py` deja de funcionar. La forma de lanzar la app es `uv run vg-notebook [path]`, o `bash vg-notebook.sh [path]`, que se mantiene.
- **Empaquetado**: se arregla `pyproject.toml`. Se elimina `py-modules` (que apunta a `theme_manager.py`, inexistente en la raíz). `theme.json` pasa a ser un recurso del paquete. Se fija `requires-python = ">=3.11"` (B16: `StrEnum`) y `textual>=8,<9`.
- **Tooling**:
  - `ruff` (lint + format), `pyright` (modo básico) y `pre-commit`.
  - Un workflow de GitHub Actions que ejecuta lint, type-check y pytest en Python 3.11, 3.12 y 3.13.
  - Configuración de pytest en `pyproject.toml`.
- **Aislamiento de tests**: hoy los tests escriben en el `config.json` del repositorio (por ejemplo, `test_settings_modal_saves_csv_delimiter`). Una fixture garantizará que ningún test toque ficheros fuera de `tmp_path`.
- **Script de lanzamiento**: `vg-notebook.sh` delega completamente en `uv`. Se elimina la mezcla con `python3 -m venv` + `pip`, que además instala dependencias incompletas.
- **Limpieza del repositorio**: se sacan del índice `__pycache__/`, `*.pyc`, `vg_notebook.egg-info/`, `.DS_Store`, `.env`, `.idea/` y `config.json` (que contiene rutas personales). Se completa `.gitignore`.
- **Código muerto y avisos**: se elimina `self.dark = True` (B17). Se eliminan imports sin uso y bloques `if TYPE_CHECKING: pass`, y se corrigen los avisos que destapen ruff y pyright **sin cambiar comportamiento**.
- **Documentación**:
  - `README.md` y `AGENTS.md` se actualizan con los atajos reales, la estructura nueva y los comandos de test, lint y lanzamiento.
  - `REFACTORING.md`, `THEME_REFACTORING.md` y `csv-refactor.md` se mueven a `docs/history/`.

### Fuera de alcance

- Cualquier corrección funcional del editor CSV (C1–C5, B11–B15). Es el change `csv-data-integrity`.
- Operaciones de fichero seguras, "guardar como", pestañas huérfanas (C6–C8, B1, B2). Es el change `safe-file-operations`.
- Modales, mensajes Textual, modelo de documento, registro de lenguajes y temas por ámbito (§4). Son changes de la fase 2.
- Bugs de teclado (B6–B10). Es el change `editor-keyboard-ux`.
- Mover `config.json` y `theme.json` de usuario a un directorio de configuración del sistema. Se mantiene la ubicación actual: `config.json` en el directorio de trabajo.
- Eliminar la capa de compatibilidad para tests de `EditorTextArea` y el shim `theme_manager`. Se moverán con el resto del código, pero se eliminan en `language-registry` y `scoped-themes`.

## Capabilities

### New Capabilities

- `app-launch`: cómo se instala y se lanza la aplicación (entry point, versión mínima de Python, argumento de ruta inicial: directorio, fichero existente o fichero inexistente).
- `tab-management`: pestañas por fichero (sin duplicados al reabrir), marcador de cambios sin guardar, ficheros sin título, navegación entre pestañas y confirmación al cerrar o salir con cambios.
- `file-explorer`: barra lateral con árbol ASCII, apertura de ficheros, mostrar/ocultar, cambio de foco, redimensionado con ratón y borrado con confirmación.
- `text-editing`: comportamiento del editor de texto (atajos de edición y navegación, portapapeles, duplicar línea, sangrado con Tab, modos por tipo de fichero: Markdown, env, PDF de solo lectura y detección de lenguaje).
- `editing-assistants`: ayudas de escritura por lenguaje (auto-pares y envoltura de selección, listas y bloques de código Markdown, asistencias JSON y `.env`).
- `csv-editing`: vistas tabla y raw del CSV con alternancia `Ctrl+,`, colores por columna, edición de celdas y cabecera, deshacer/rehacer, inserción de filas y anchos de columna persistentes. Solo el comportamiento que hoy es correcto.
- `theming`: carga del tema desde `theme.json` (formato por ámbitos y plano heredado, alias), con vuelta al tema por defecto si falta o es inválido.
- `app-configuration`: persistencia de la configuración (delimitador CSV, ancho de la barra lateral y anchos de columna), con validación y valores por defecto ante ficheros corruptos.

### Modified Capabilities

_Ninguna: el proyecto no tiene specs previas._

## Impact

- **Código**: se mueven todos los módulos Python a `src/vg_notebook/` y se reescriben todos los imports (código y tests). Se elimina `tests/__init__.py` y su manipulación de `sys.path`.
- **Ficheros nuevos**:
  - `.github/workflows/ci.yml`
  - `.pre-commit-config.yaml`
  - `tests/conftest.py` con contenido
  - `openspec/specs/*` (al archivar el change)
  - `docs/history/`
- **Dependencias**:
  - Desarrollo: se añaden `ruff`, `pyright` y `pre-commit`.
  - Runtime: se acota `textual`. Pandas se mantiene en este change; se eliminará en `csv-data-integrity`.
- **Usuarios**: cambia el comando de lanzamiento directo (`uv run main.py` → `uv run vg-notebook`). `config.json` deja de versionarse, así que cada usuario tendrá el suyo, que la app crea al guardar un ajuste.
- **Entorno de desarrollo**: se necesita `uv` y Python ≥ 3.11 instalados localmente para ejecutar los tests. Hoy no están en esta máquina.
