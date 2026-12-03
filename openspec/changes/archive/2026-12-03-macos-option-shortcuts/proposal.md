# Proposal

## Why

El usuario informó (2026-12-02) de dos problemas al usar la app en macOS:

- **`Ctrl+,` no hace nada.** Ese atajo alterna la vista previa de Markdown y las vistas del CSV.
- **Los atajos `Alt+…` deberían funcionar con `Option`.**

La causa está en el terminal, no en la app:

- `Ctrl+,` no tiene código en la codificación clásica de teclas. Solo llega en terminales que hablan el protocolo de teclado de kitty (Ghostty, kitty, WezTerm, iTerm2 con "CSI u"). Terminal.app, iTerm2 por defecto y el terminal de VS Code no lo envían.
- En macOS, `Option` no es `Alt`. Por defecto (Terminal.app sin "Use Option as Meta key", que es la configuración de este equipo) `Option+letra` escribe un carácter: `Option+P` → `π`, `Option+Z` → `Ω`, `Option+C` → `ç` o `©`, `Option+A` → `å`. Ese carácter llega como texto y se inserta en el editor.
- `Option+Tab` y `Option+Enter` llegan como `Tab` y `Enter` salvo con el protocolo de kitty, así que no hay forma de distinguirlos.

Este hallazgo no estaba en `notes/analisis-2026-11-27.md`, cuyo análisis no tuvo en cuenta macOS. El análisis solo citaba `Ctrl+T` como atajo antiguo del README (§ "README desactualizado").

## What Changes

- **En macOS, `Option+letra` hace lo mismo que `Alt+letra`** en todos los atajos de letra:
  - `Option+P`: vista dividida;
  - `Option+Z`: ajuste de línea;
  - `Option+C` / `Option+A` en la barra de búsqueda: mayúsculas / reemplazar todas.

  Funciona tanto si el terminal envía `Alt` como si envía el carácter de `Option`. Se aceptan los caracteres de las distribuciones US, ABC, británica, española (ISO y tradicional), latinoamericana y portuguesa: `π`, `Ω`, `ç`, `©`, `å`. Se comprobaron con `UCKeyTranslate` de macOS en este equipo. Fuera de macOS esos caracteres se siguen escribiendo con normalidad.
- **En macOS los atajos se muestran como `Option+…`** (pie de atajos, README) en lugar de `Alt+…`.
- **`Ctrl+T` alterna la vista** igual que `Ctrl+,`: tabla y texto del CSV, texto y vista previa de Markdown. `Ctrl+T` llega desde cualquier terminal, y `Ctrl+,` se mantiene. El pie muestra `Ctrl+T`.
- **Comandos nuevos en la paleta** para los atajos que algunos terminales no envían:
  - "toggle view" (`Ctrl+,` / `Ctrl+T`);
  - "toggle focus" (`Alt+Tab` / `Option+Tab`);
  - "insert row" (`Alt+Enter` / `Option+Enter` en la tabla CSV).
- **README**: una nota sobre macOS que explica qué atajos con `Option` dependen del terminal y cómo activar `Option` como `Meta`.

### Decisiones tomadas sin preguntar

- **`Ctrl+T` como alternativa a `Ctrl+,`.** Es una de las dos teclas `Ctrl+letra` libres: el `TextArea` de Textual usa `Ctrl+E/K/U`, y la app el resto. Además recuerda a "Toggle". `Option+,` no sirve porque escribe `≤` o `„` según la distribución.
- **Alias por carácter, solo en macOS, y como mapa de teclas de la plataforma.** Así se mantiene la regla de siempre: si el usuario asigna sus propias teclas en `keybindings`, las suyas sustituyen a las de serie, también a los alias. Quien necesite escribir `π` u `Ω` en macOS puede dejar el atajo solo en `alt+p` / `alt+z`.
- **`Option+Tab` y `Option+Enter` no se pueden arreglar en la app.** Se documentan, y su alternativa es la paleta.

### Fuera de alcance

- **`Option+Backspace` con "Use Option as Meta key" activado.** El terminal envía `ESC DEL`, que Textual traduce a `ctrl+w`, y la app lo interpreta como cerrar pestaña (con confirmación si hay cambios). No se puede distinguir de un `Ctrl+W` real sin acceder a partes privadas de Textual. Se documenta en el README.
- **Distribuciones de teclado no latinas o con Z/Y cambiadas** (alemana, francesa…). Se pueden configurar con `keybindings`.
- **`Option+←/→`.** Terminal.app ya envía `ESC b` / `ESC f`, que Textual entiende como `Ctrl+←/→`, y eso ya mueve por palabras.

## Capabilities

### New Capabilities

- `keyboard-shortcuts`: cómo se interpretan y se nombran los atajos según el sistema y el terminal: `Option` en macOS, nombres de las teclas y alternativas en la paleta para los atajos que no todos los terminales envían.

### Modified Capabilities

- `markdown-preview`: "Alternar la vista previa" también con `Ctrl+T` y con el comando "toggle view".
- `csv-editing`: "Alternar vista de tabla y texto" también con `Ctrl+T` y "toggle view"; "Insertar filas" también con el comando "insert row".
- `file-explorer`: "Cambio de foco" también con el comando "toggle focus".

## Impact

- **Código**:
  - `editing/keys.py`: caracteres de `Option`, `platform_keymap()`, `shortcut_label()`, `CTRL_T`;
  - `app.py`: bindings y `_apply_keymap` (mezcla el mapa de la plataforma bajo el del usuario), `action_insert_row`;
  - `editing/text_keys.py`: `check_consume_key`;
  - `ui/widgets/find_bar.py`: bindings con prioridad y `check_consume_key` en sus campos;
  - `editors/csv_editor.py`;
  - `ui/commands.py`.
- **Docs**: `README.md` y `AGENTS.md`.
- **Tests**: un fichero nuevo, `tests/test_macos_shortcuts.py`, que simula macOS con `monkeypatch`.
