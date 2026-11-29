# Proposal

## Why

El análisis pedía un ajuste de línea que se pudiera activar y desactivar, importante para Markdown en prosa (`notes/analisis-2026-11-27.md` §10, punto 9).

Un guion en la app real (2026-11-30) mostró que la premisa del análisis no era exacta. El `TextArea` de Textual ajusta por defecto (`soft_wrap=True`), así que hoy se ajusta todo: Markdown y texto plano, pero también el código y la vista de texto del CSV. En esos dos el ajuste estorba: una fila de CSV larga se parte y deja de verse como una fila. Además no hay forma de cambiarlo, porque `Alt+Z` no hace nada. Es el siguiente change de la fase 4.

## What Changes

- **`Alt+Z`, o "toggle word wrap" en la paleta**, activa o desactiva el ajuste de línea visual en la pestaña de texto activa. Funciona en el editor y en la vista de texto del CSV. El texto no cambia: solo cómo se muestra.
  - Sale un aviso: `Word wrap on` / `Word wrap off`.
  - Cada pestaña recuerda su estado mientras está abierta.
- **Por defecto** se siguen ajustando Markdown y texto plano (prosa). El código y la vista de texto del CSV dejan de ajustarse.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **`Alt+Z`**, el atajo habitual para esto en otros editores.
- **El valor por defecto depende del lenguaje**, mediante un campo `soft_wrap` del registro de lenguajes.
- **Un aviso, sin cambiar la barra de estado**, para no alterar su formato.

### Fuera de alcance

- Guardar la preferencia en `config.json` y ajustar a una columna fija.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `text-editing`: se añade "Ajuste de línea".

## Impact

- **Código**:
  - `editing/languages.py`: `LanguageSupport.soft_wrap`;
  - `editing/text_keys.py`: binding `alt+z` y `action_toggle_word_wrap`;
  - `editor.py`: valor por defecto según el lenguaje;
  - `ui/commands.py`: comando de la paleta;
  - `app.py`: `action_toggle_word_wrap`.
- **Tests**: un fichero nuevo, `tests/test_word_wrap.py`.
