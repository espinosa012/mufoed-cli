# Tasks

## 1. Línea base

- [x] 1.1 Ejecutar `uv run pytest -q`, `uv run ruff check` y `uv run pyright` en `refactor/language-registry`, y contar las supresiones `pyright: ignore` en `src` (deben ser 3). Anotar el resultado en "Línea base" al final de este fichero. Capturar además los tokens resaltados de una línea `.env` y de un encabezado Markdown de ejemplo, para compararlos en 3.1.

## 2. Registro

- [x] 2.1 Crear `src/vg_notebook/editing/languages.py` con `LanguageSupport`, `REGISTRY`, `PLAIN_TEXT`, `PROSE_PAIRS`, `CODE_PAIRS`, `support_for_path` y `support_for_language`, con las consultas movidas desde `editor.py` (D1). `LanguageDetector` delega en el registro. Tests en `tests/test_languages.py`:
  - cada extensión de la spec "Detección de lenguaje por extensión" da su lenguaje;
  - las reglas `.env`, `.env.*` y `*.env`, y que `prod.env` gana a la extensión;
  - una extensión desconocida da `None`;
  - Markdown y el texto plano usan `PROSE_PAIRS`, y JSON, Python y env usan `CODE_PAIRS`;
  - cada gramática registrada se construye con la API pública.

## 3. Editor

- [x] 3.1 Registrar las gramáticas desde el registro con `tree_sitter.Language(...)` (D2), eliminar el import privado y el truco `bash → env`, y despachar las teclas recorriendo los asistentes del lenguaje (D3). El caso de envolver con comillas de JSON pasa a `JsonAssistant`. Verificar:
  - que `grep -rn "_text_area\|pyright: ignore" src` no devuelve nada;
  - que pyright da 0 errores;
  - que los tokens de 1.1 coinciden;
  - que pasan los tests de JSON, env y Markdown existentes.

## 4. Pares y carácter tecleado

- [x] 4.1 Añadir a `PairsAssistant` el conjunto por lenguaje, el salto del cierre y la regla de no abrir comillas tras un alfanumérico (D4). Unificar `TextUtils.typed_char` (D5). Tests de app para los escenarios:
  - "Paréntesis", "Apóstrofo en Markdown", "Comilla simple en código" y "Comilla tras una letra";
  - "Cerrar un paréntesis auto-insertado" y "Cerrar una comilla a mano";
  - que con selección, `[` sigue envolviendo en `.txt` y `'` envuelve en `.py`.

  Test unitario de `typed_char` con los casos de D5.

## 5. Capa de compatibilidad

- [x] 5.1 Migrar las llamadas de `tests/test_editor.py` según D6 con un script, revisando el diff. Eliminar los delegados de `EditorTextArea` y las variantes de `get_typed_char` de los asistentes. Verificar que el número de tests no baja, que ninguna expectativa cambia (revisión del diff de líneas `assert`) y que `grep -n "Compatibility Layer" src/vg_notebook/editor.py` no devuelve nada.

## 6. Documentación

- [x] 6.1 `AGENTS.md`: el registro de lenguajes como fuente de verdad (cómo añadir un lenguaje), los auto-pares de prosa y código con el salto del cierre, y la política de supresiones sin pendientes. README: los auto-pares por tipo de fichero. `notes/analisis-2026-11-27.md`: marcar B7 y §4.5/§5 como resueltos y anotar que B9 no se reproduce.

## 7. Verificación final

- [x] 7.1 En un clon limpio, `uv sync --locked`, ruff, formato, pyright con 0 errores y **0 supresiones en `src`**, `pytest -q` y `pre-commit run --all-files`, todo en verde.
- [x] 7.2 Repetir los recorridos guionizados de los changes anteriores (deben dar el mismo resultado) y añadir los escenarios de la delta con pulsaciones reales en `.md`, `.txt` y `.py`.
- [x] 7.3 Ejecutar `openspec validate language-registry --strict` y `openspec validate --specs --strict`.

## Workflow follow-up

- Commits por bloque en `refactor/language-registry`.
- Archivar con `/opsx:archive`, que sincroniza la delta de `editing-assistants`.
- Siguientes changes: `scoped-themes` y `editor-keyboard-ux`.

## Línea base

- 2026-11-28, rama `refactor/language-registry` (bcad8d6): pytest `431 passed in 63.18s (0:01:03)`; pyright `0 errors, 53 warnings, 0 informations`; `pyright: ignore` en `src`: **3**. Tokens de resaltado de referencia (`.env`, `.md`, `.json`, `.py`) guardados en la carpeta temporal (`tokens.before.json`) para compararlos en 3.1.

## Notas de implementación

- **1.1, captura de tokens**: el script vuelca `_highlights` de `EditorTextArea` para ejemplos `.env`, `.md`, `.json` y `.py`. Tras 2.1 y 3.1, la salida es **idéntica byte a byte** a la de referencia.
- **5.1**:
  - 68 llamadas de `tests/test_editor.py` migradas según D6; el número de líneas `assert` se mantiene (135) y el de tests también (473 en total).
  - Se eliminan 32 asignaciones `editor = EditorTextArea(...)` que solo existían para llamar a métodos que ahora son estáticos.
  - `_wrap_selection_with_pair` tenía lógica propia; pasa a `PairsAssistant.wrap_selection` (público), que usa también el envoltorio por teclado.
  - `editor.py` pasa de unas 550 a 286 líneas.
- **Proceso**: el commit de 2.1 entró con un error de pyright en un test, por el mismo `| tail -1` que en `modal-screens-refactor`. Se corrigió con `--amend`, y desde entonces todos los commits pasan por un script de comprobación que falla de verdad (ruff, formato, pyright con "0 errors" y pytest).
- **7.1**: el primer clon limpio falló en `ruff format --check`, porque esta versión de ruff también formatea los bloques de Python dentro de los `.md` y el ejemplo de `design.md` (D3) no cumplía. El script de comprobación solo miraba `src` y `tests`, pero el CI y pre-commit miran todo el repositorio. Se formateó el ejemplo y el script ahora comprueba lo mismo que el CI. Con eso, en el clon limpio pasan ruff, el formato, pyright (0 errores y **0 supresiones en `src`**, antes 3), pytest (**473**, antes 431) y los 9 hooks.
- **7.2**: los recorridos de los changes anteriores dan lo mismo que entonces: 24/24, 29/29, 21/21 y 12/12. El recorrido nuevo de esta delta, con pulsaciones reales en `.md`, `.txt`, `.py` y `.env`, da **9/9**.
- **7.3**: `openspec validate language-registry --strict` y `openspec validate --specs --strict` pasan.
