# Tasks

## 1. Línea base

- [ ] 1.1 Ejecutar la puerta completa (ruff, ruff format, pyright, pytest) y guardar el volcado de tokens resaltados (`tokens.py`) de `.env`, `.md`, `.json` y `.py` como referencia
- [ ] 1.2 Añadir tests que fallan hoy:
  - `boolean` en `.py` vale `#ff79c6` y en `.json` vale `#50fa7b`.
  - Un color inválido no tira la app.
  - Un `theme.json` en el directorio de trabajo tiene efecto.
  - `csv.column_colors` descarta colores inválidos.
  - El tema de la app es `dracula`.

## 2. Validación por token

- [ ] 2.1 `StyleParser.try_parse(value) -> Style | None` (captura `StyleSyntaxError` y `ColorParseError`, y rechaza lo que no sea una cadena)
- [ ] 2.2 Test: todos los valores de `DEFAULT_THEME` y del `theme.json` del paquete se pueden parsear

## 3. Cargador por ámbitos y capas

- [ ] 3.1 `ThemeLoader(theme_path=None, user_theme_path=None)`:
  - capas por defecto ← paquete (o `theme_path`) ← usuario (`Path.cwd() / "theme.json"`);
  - cada capa admite formato por ámbitos o plano, con alias;
  - un valor inválido no sobrescribe el de la capa anterior.
- [ ] 3.2 `styles_for(scope)` (`common` más el ámbito) y estilos CSV desde `common` + `csv`, con `column_colors` filtrada
- [ ] 3.3 Mantener `load()` y `load_theme` (diccionario aplanado) para la compatibilidad del shim, y adaptar los tests existentes

## 4. Tema por lenguaje en el editor

- [ ] 4.1 `LanguageSupport.theme_scope`: `markdown`, `json`, `python`, `bash`→`shell` y `env`; el resto `None`
- [ ] 4.2 `build_text_area_theme(theme_path=None, *, scope=None)` con nombre `vg_notebook-<scope>`
- [ ] 4.3 `EditorTextArea._apply_language` registra y activa el tema del ámbito, y deja de registrarlo en `__init__`
- [ ] 4.4 `CsvEditor` usa los estilos CSV del nuevo cargador

## 5. Interfaz

- [ ] 5.1 `VgNotebookApp` fija `self.theme = "dracula"`

## 6. Documentación

- [ ] 6.1 Actualizar en `AGENTS.md`:
  - la sección "Theme system": ámbitos reales, capas, `./theme.json`, valores inválidos y `dracula`;
  - quitar la nota de "flattened".
- [ ] 6.2 Marcar §4.7 como resuelto en `notes/analisis-2026-11-27.md`

## 7. Verificación

- [ ] 7.1 Puerta completa en verde (comprobando los códigos de salida) y `openspec validate scoped-themes --strict`
- [ ] 7.2 Comparar el volcado de tokens con la línea base: solo deben cambiar los tokens que pisaba otro ámbito (p. ej. `boolean` fuera de JSON)
- [ ] 7.3 Recorridos guionizados sin regresiones (walkthrough, walk_csv, walk_files, walk_modals, walk_pairs) y un recorrido nuevo con un `theme.json` de usuario que tenga un color inválido
- [ ] 7.4 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
