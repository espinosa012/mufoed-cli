# Design

## Context

- `_save_content(content, path)` guarda de forma atómica, actualiza la firma en disco, notifica `Saved <nombre>` y avisa de los errores.
- `_disk_signatures` guarda, por ruta abierta, la firma de la última lectura o escritura de la app. `FileManager.disk_signature` da la firma actual.
- `TabManager` conoce las pestañas: `panes()`, `pane.editor`.

## Decisions

### D1. Configuración
`ConfigManager.autosave_seconds -> int` es 0 si falta o no es un entero ≥ 0. Si es mayor que 0, sube a un mínimo de 2.

### D2. Intervalo y pasada
- En `on_mount`, si `autosave_seconds > 0`, se lanza `set_interval(autosave_seconds, self.autosave)`.
- `autosave()` no hace nada si hay un diálogo abierto. Si no, para cada documento de `TabManager.documents()` que tenga `file_path`, esté `dirty`, no sea `is_read_only` y cuya firma en disco coincida con la registrada, llama a `_save_content(doc, path, quiet=True)`.
- `_save_content` gana `quiet: bool = False`, que evita el aviso `Saved …`. Los errores se avisan igual.

## Risks / Trade-offs

- **El autoguardado escribe en el disco del usuario sin que lo pida explícitamente.** Por eso está desactivado por defecto.

## Migration Plan

La clave es opcional.

## Open Questions

_Ninguna._
