# Design

## Context

- **Detección**: `LanguageDetector.detect_language(path)` aplica la regla de los ficheros `.env` y después un diccionario de 12 extensiones.
- **Resaltado**: `EditorTextArea` contiene `MARKDOWN_LEVEL_QUERY` y `ENV_HIGHLIGHT_QUERY`.
  - Las registra con `register_language(name, get_language(...), query)`, donde `get_language` viene de `textual.widgets._text_area` (privado). Son 3 supresiones de pyright.
  - El modo env se construye con `language="bash"` y después pasa a `"env"`.
- **Asistentes**: `_on_key` despacha con `if self.language == "env" / "markdown" / "json"` y al final pasa por `PairsAssistant`, que usa `AUTO_CLOSE_PAIRS = ( [ { " '` en todos los lenguajes.
  - JSON tiene un caso especial en `editor.py` (`_handle_json_wrap_selection`).
  - `get_typed_char` está repetido en `EnvAssistant`, `JsonAssistant`, `MarkdownAssistant` y `PairsAssistant` (y en `editor._get_typed_char_for_json`).
- **Capa de compatibilidad**: unos 30 métodos de `EditorTextArea` (`_should_*`, `_list_continuation_for_line`…) solo delegan en los asistentes para los tests, con 61 llamadas en `tests/test_editor.py`.
- **API pública disponible**: `tree_sitter.Language(tree_sitter_markdown.language())` y `tree_sitter.Language(tree_sitter_bash.language())`, ambos paquetes instalados con `textual[syntax]`.

Motivación: `proposal.md`. Comportamiento: `specs/editing-assistants` (delta) y las specs vigentes de `text-editing` y `editing-assistants`.

## Goals / Non-Goals

**Goals:**

- Una única tabla de lenguajes que es la fuente de verdad para detección, resaltado, asistentes y pares.
- Cero accesos a APIs privadas de Textual y cero supresiones de pyright en `src`.
- Que los asistentes se prueben directamente y que `EditorTextArea` no tenga métodos que solo existen para los tests.

**Non-Goals:**

- Cambiar las reglas de los asistentes de Markdown, JSON y env, más allá de que JSON absorbe su caso especial.
- Cambiar qué extensiones se reconocen.

## Decisions

### D1. `LanguageSupport` y `REGISTRY`

```python
@dataclass(frozen=True)
class LanguageSupport:
    name: str                                   # lo que ve TextArea.language ("markdown", "env", "python"…)
    extensions: frozenset[str] = frozenset()
    filename_rule: Callable[[str], bool] | None = None   # p. ej. .env, .env.*, *.env
    grammar: Callable[[], Language] | None = None        # solo los registrados por nosotros
    highlight_query: str | None = None
    assistants: tuple[type[EditingAssistant], ...] = ()
    pairs: frozenset[str] = CODE_PAIRS          # PROSE_PAIRS = ( [ { "   CODE_PAIRS = ( [ { " '

REGISTRY: tuple[LanguageSupport, ...]
PLAIN_TEXT = LanguageSupport(name="", pairs=PROSE_PAIRS)   # sin lenguaje reconocido

def support_for_path(path: Path) -> LanguageSupport | None
def support_for_language(name: str | None) -> LanguageSupport   # PLAIN_TEXT si no está
```

- Entradas:
  - `env`: `filename_rule`, gramática bash, `ENV_HIGHLIGHT_QUERY` y `EnvAssistant`.
  - `markdown`: `.md`, gramática markdown, `MARKDOWN_LEVEL_QUERY`, `MarkdownAssistant` y `PROSE_PAIRS`.
  - `json`: `.json` y `JsonAssistant`.
  - Las 9 restantes con sus extensiones y los lenguajes integrados de Textual.
- El orden importa: `env` va primero, porque `prod.env` gana a la extensión.
- Las consultas de resaltado se mueven de `editor.py` a `languages.py`.
- `LanguageDetector.detect_language` y `is_env_filename` se mantienen como fachada fina sobre el registro.

### D2. Registro de gramáticas en el editor

Al cambiar de lenguaje (constructor y `set_language_for_path`), si la entrada tiene `grammar`, `EditorTextArea` llama a `register_language(name, entry.grammar(), entry.highlight_query)` una sola vez por instancia y nombre, y después a `self.language = name`.

- El truco de construir con `"bash"` y renombrar a `"env"` desaparece: se registra `env` antes de asignarlo.
- `MARKDOWN_LEVEL_QUERY` y `ENV_HIGHLIGHT_QUERY` se conservan como alias de clase que apuntan a las del registro, por si algún test externo los usa.
- **Alternativa descartada:** copiar la lógica de `textual._tree_sitter.get_language`. Seguiría dependiendo de un detalle interno, y la API pública de `tree_sitter` ya cubre el caso.

### D3. Despacho de teclas

```python
async def _on_key(self, event):
    if self.read_only:
        return await super()._on_key(event)
    for assistant in self._assistants:  # instancias de support.assistants
        if await assistant.handle_key(event):
            return
    if await self._pairs_assistant.handle_key(event):
        return
    await super()._on_key(event)
```

- `self._assistants` se reconstruye al cambiar de lenguaje, y `PairsAssistant` recibe `support.pairs`.
- El caso de envolver la selección con comillas en JSON pasa al principio de `JsonAssistant.handle_key`; `handle_wrap_selection` deja de devolver valores que nadie usa.
- **Alternativa descartada:** un bus de eventos con prioridades. Es innecesario con tres asistentes.

### D4. `PairsAssistant`

- `PairsAssistant(editor, pairs)`. El mapa de cierre sigue siendo `( ) [ ] { } " " ' '`, filtrado por `pairs` para abrir.
- **Saltar el cierre**: sin selección, si el carácter tecleado es un cierre (`) ] } " '`) y el siguiente carácter es ese mismo, se mueve el cursor a la derecha. Se comprueba **antes** de abrir, de modo que una comilla igual a la siguiente salta en lugar de abrir un par.
- **Comillas tras alfanumérico**: no se abre el par si el carácter anterior es `str.isalnum()` y el tecleado es `"` o `'`, y la tecla sigue su curso normal.
- El borrado de un par vacío con `Backspace` no cambia.
- **Envolver la selección** usa el mismo conjunto `pairs` del lenguaje. En Markdown, `'` con selección escribe la comilla como cualquier otra tecla.
- **Orden respecto a JSON**: JSON ya gestiona sus comillas (salto más `: `) y va antes que `PairsAssistant`; no cambia.

### D5. `TextUtils.typed_char(event)`

Una única función:

1. `event.character`, salvo que sea `"̀"` (acento grave combinable), que se convierte en `` ` ``.
2. `event.key` si tiene longitud 1.
3. Mapa de nombres: `quotation_mark` → `"`, `apostrophe` → `'`, `grave_accent`, `dead_grave` y `dead_grave_accent` → `` ` ``.
4. Cualquier nombre que contenga `grave` → `` ` ``.

Es exactamente la unión de las 4 variantes actuales. Las variantes pasan a delegar en ella y después se eliminan.

### D6. Tests sin capa de compatibilidad

Correspondencia de la migración (las mismas entradas y los mismos resultados esperados):

| Antes (`editor.…`) | Después |
|---|---|
| `_list_continuation_for_line`, `_is_empty_list_item_line`, `_should_expand_markdown_fence` | `MarkdownAssistant.get_list_continuation` / `is_empty_list_item` / `should_expand_fence` (estáticos) |
| `_should_delete_empty_pair_on_backspace`, `_wrap_selection_with_pair` | `PairsAssistant(editor, CODE_PAIRS)` |
| `_should_insert_json_*`, `_is_json_key_closing_quote`, `_insert_json_colon_after_key`, `_json_prefix_allows_key`, `_json_block_indentation` | métodos de `JsonAssistant(editor)` |
| `_should_insert_env_equals_*` | `EnvAssistant(editor)` |
| `_line_indent`, `_advance_location`, `_ordered_locations`, `_typed_char_from_event` | `TextUtils.*` |
| `_is_env_filename`, `_detect_language_for_path` | `LanguageDetector.*` |

Todo esto se hace con un script de reescritura revisado a mano, y después se eliminan los delegados de `EditorTextArea`.

## Risks / Trade-offs

- [Al registrar `env` directamente con la gramática bash podría cambiar el resaltado si Textual hacía algo más al construir con `"bash"`] → Test: un fichero `.env` produce los mismos estilos de token para clave, cadena y comentario que antes, comparando los tokens resaltados en una línea de ejemplo antes y después del change.
- [Saltar el cierre puede sorprender si el usuario quiere de verdad dos `))`] → Es el comportamiento estándar de los editores. Basta escribirlo con el cursor en otro sitio o borrar el salto.
- [El script de migración de tests puede cambiar lo que se comprueba] → Se revisa el diff y el número de tests se mantiene. Ninguna expectativa (`assert … == …`) cambia salvo los nombres de llamada.

## Migration Plan

No hay migración de datos. Para el usuario, cambian los auto-pares tal como describe la delta. Rollback: revertir los commits.
