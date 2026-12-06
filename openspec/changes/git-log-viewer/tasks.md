# Tasks

## 1. Línea base

- [ ] 1.1 Puerta completa en verde antes de empezar (`uv run ruff check`, `uv run pyright`, `uv run pytest`); hoy "git diff" abre `DiffModal` y no existen "git log" ni "git log (current file)".

## 2. Modelo git (sin Textual)

- [ ] 2.1 `managers/git.py`: `run_bytes`, `LogEntry` (`is_merge`, `pull_request`), `parse_graph_log`, `log` (todas las ramas / actual / fichero con `--follow`) (D1, D2). Test: parseo de una salida fija con conectores y ANSI, y repo real con un merge.
- [ ] 2.2 `CommitDetails` / `commit_details`, `ChangedFile` / `parse_changes` / `changed_files` / `local_changes` (con borrados), `show_file`, `decode_text` (D2). Test: commit raíz, merge (primer padre), renombrado, binario.

## 3. Diff a pantalla partida

- [ ] 3.1 `editing/side_by_side.py` `build_rows` con filas `equal`/`delete`/`insert`/`modified`, tramos intra-línea y `changes` (D3). Test: añadida, borrada, modificada, bloques, textos iguales, vacío ↔ texto.
- [ ] 3.2 `theme/builder.py` `load_diff_styles` desde la paleta (D6). Test: una paleta de usuario cambia los fondos.
- [ ] 3.3 `ui/widgets/side_by_side_view.py` `SideBySideView` (Line API, scroll sincronizado y horizontal, `n`/`p`/`F7`/`Shift+F7`, `ChangeChanged`) (D4). Test en una `App` vacía: líneas pintadas alineadas, salto al cambio 2/2.
- [ ] 3.4 `ui/screens/diff_screen.py` `DiffScreen` (cabecera, `change i/N`, `No differences`, `Binary file`, `Esc`) (D5). Test en `App` vacía.

## 4. Historial

- [ ] 4.1 `ui/screens/git_log_screen.py` `GitLogScreen`: carga en thread, tabla con grafo / refs / `PR #N` / autor / fecha / hash, fila `Local changes`, cabecera con alcance y número (D5). Test: repo real con tres commits, merge y PR.
- [ ] 4.2 Filtro de texto (oculta el grafo), `b` rama actual, `m` merges/PRs. Test: filtrar por autor, `b`, `m`.
- [ ] 4.3 Panel de detalles y lista de ficheros; `Enter` en la tabla → ficheros; `Enter` en un fichero → `DiffScreen`; `Esc` vuelve con la misma selección. Test.

## 5. App

- [ ] 5.1 `app.py`: `action_git_log`, `action_git_log_file`; "git diff" con `DiffScreen` (HEAD ↔ texto de la pestaña); borrar `DiffModal`; comandos en `ui/commands.py` (D7). Tests: `tests/test_git_log.py` (abrir, sin repo, fichero, sin historial) y `TestDiffDialog` adaptado (cambios sin guardar, sin cambios).

## 6. Documentación

- [ ] 6.1 README (comandos y teclas), AGENTS.md (sección Git y lista de tests), punto 10 de §10 del análisis.

## 7. Verificación

- [ ] 7.1 `uv run ruff check`, `uv run ruff format --check`, `uv run pyright` (0 errores) y `uv run pytest` en verde.
- [ ] 7.2 Prueba manual en este repositorio con `uv run mufoed-cli`: "git log", filtro, `b`, `m`, abrir un diff de un commit y "git diff" con cambios sin guardar.

## Workflow follow-up

- Archivar el cambio (`/opsx:archive`) sincronizando `git-history`, `side-by-side-diff` y `git-integration`.
