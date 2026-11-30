# Tasks

## 1. Implementación

- [ ] 1.1 `git.BranchInfo`, `parse_branch`, `branch_info` (D1)
- [ ] 1.2 `status.branch_status` y `_refresh_status` (D2)
- [ ] 1.3 Leer la rama en el worker de git (D3)
- [ ] 1.4 `GitChangesProvider`, `action_git_changes` y comando de paleta (D4)

## 2. Tests

- [ ] 2.1 `tests/test_git_branch.py`:
  - parseo de las cabeceras (con rama remota, sin ella, *detached*, sin commits);
  - texto de la barra;
  - barra en la app (al arrancar, tras un commit, sin pestañas, sin repositorio);
  - "git changes" (abrir, sin cambios, sin repositorio).

## 3. Documentación

- [ ] 3.1 README, AGENTS.md y el análisis

## 4. Verificación

- [ ] 4.1 Puerta completa en verde y `openspec validate git-branch-status --strict`
- [ ] 4.2 Sondeo visual de la barra de estado
