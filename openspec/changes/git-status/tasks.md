# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Guion: hoy el explorador no muestra estado de git y no existe "git diff".

## 2. Implementación

- [x] 2.1 `managers/git.py`: `run_git`, `repo_root`, `status` (todas las letras, renombrados, conflictos, nombres con espacios) y `diff` (con seguimiento y sin él) (D1)
- [x] 2.2 `AsciiDirectoryTree.set_git_status` y `render_label` (D2)
- [x] 2.3 App: raíz del repositorio, worker periódico y refresco tras operaciones (D3)
- [x] 2.4 `DiffModal`, `action_git_diff` y comando "git diff" (D4)

## 3. Tests

- [x] 3.1 `tests/test_git_status.py` (se saltan sin `git`):
  - parseo del porcelain;
  - marcas en el explorador (modificado, nuevo, carpeta);
  - sin repositorio;
  - refresco tras guardar;
  - diff (con cambios, sin cambios, sin seguimiento, `Esc`).

## 4. Documentación

- [x] 4.1 README, AGENTS.md y el punto 10 de §10 del análisis, indicando que las operaciones siguen pendientes

## 5. Verificación

- [x] 5.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate git-status --strict`
- [x] 5.2 Recorridos guionizados sin regresiones
- [ ] 5.3 Clon limpio: `uv sync --locked`, puerta completa y pre-commit
