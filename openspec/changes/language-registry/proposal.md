# Proposal

## Why

Lo que sabe el editor sobre cada lenguaje está repartido en tres sitios:

- un diccionario de extensiones en `LanguageDetector`;
- consultas tree-sitter embebidas en `EditorTextArea`, registradas con `get_language`, una función **privada** de Textual (`textual.widgets._text_area`) que es el origen de las 3 últimas supresiones de pyright (`TODO(language-registry)`);
- una cadena de `if self.language == ...` en `EditorTextArea._on_key`, con un caso especial de JSON incrustado.

Además, los auto-pares son iguales en todos los lenguajes:

- `'` se duplica al escribir prosa en Markdown (`don't` acaba como `don''t`).
- Escribir el carácter de cierre cuando ya está a la derecha inserta otro en lugar de saltarlo. Es B7 de `bugs.md`, con las comillas.
- Se abre una comilla justo después de una letra.

`EditorTextArea` arrastra además unas 125 líneas de "capa de compatibilidad" que solo existen para los tests (§5).

Es el tercer change de la fase 2 de `notes/analisis-2026-11-27.md` (§4.5, §5, B7).

## What Changes

- **Registro de lenguajes**: un único registro (`vg_notebook/editing/languages.py`) en el que cada lenguaje declara:
  - cómo se reconoce por el nombre del fichero;
  - qué gramática y consulta de resaltado usa;
  - qué asistentes de escritura aplica;
  - qué caracteres auto-cierra.

  `LanguageDetector`, el resaltado y el despacho de teclas leen de él. Añadir un lenguaje es añadir una entrada.
- **Gramáticas por API pública**: `tree_sitter.Language(tree_sitter_markdown.language())` y equivalentes, en lugar de `textual.widgets._text_area.get_language`. Se eliminan las 3 supresiones `TODO(language-registry)`.
- **Despacho de teclas genérico**: `_on_key` recorre los asistentes del lenguaje actual y después el de pares. El caso especial de JSON (envolver la selección con comillas) pasa al propio asistente de JSON.
- **Auto-pares por tipo de fichero**, la opción que eligió el usuario:
  - Prosa (Markdown y ficheros sin lenguaje): `(`, `[`, `{`, `"`. Sin la comilla simple.
  - Código (JSON, Python, shell, env y el resto): `(`, `[`, `{`, `"`, `'`.
  - En todos: escribir el carácter de cierre cuando ya está justo a la derecha lo salta en lugar de duplicarlo (B7), y una comilla escrita justo detrás de una letra o un número no se auto-cierra.
- **Sin capa de compatibilidad**: se eliminan los métodos `_should_*` y similares de `EditorTextArea`. Sus tests pasan a probar directamente los asistentes y `TextUtils`, con las mismas entradas y resultados.
- **Un solo extractor del carácter tecleado**: las 4 copias de `get_typed_char` se unifican en `TextUtils`, conservando los casos especiales actuales (teclas muertas de acento grave, `quotation_mark`, `apostrophe`).

### Fuera de alcance

- B9 ("no se ponen las tildes"): no se reproduce en el terminal del usuario (comprobado el 2026-11-28 con «canción», «à la» y «pingüino» en un `.md`). Se mantiene el manejo actual de teclas muertas.
- Lenguajes o resaltados nuevos, y temas por lenguaje (`scoped-themes`).
- Teclado del editor: Escape, Shift+RePág y AvPág (`editor-keyboard-ux`).

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `editing-assistants`:
  - "Auto-cierre de pares" pasa a depender del tipo de fichero y no abre comillas tras una letra o un número.
  - Se añade "Saltar el carácter de cierre".

## Impact

- **Código**:
  - Nuevo `src/vg_notebook/editing/languages.py`.
  - Cambian `editor.py`, `editing/language_detector.py`, `editing/text_utils.py` y `editing/assistants/*`.
- **Tests**: los de `tests/test_editor.py` que usan la capa de compatibilidad se migran a los asistentes (61 llamadas). Se añaden escenarios de auto-pares y tests del registro.
- **Dependencias**: ninguna. `tree-sitter-markdown` y `tree-sitter-bash` ya vienen con `textual[syntax]`.
