# Tasks

## 1. Línea base

- [x] 1.1 Puerta completa en verde. Hoy no existen los comandos "git commit", "git push", "git pull", "git discard changes" ni "git file history".

## 2. Implementación

- [x] 2.1 `managers/git.py`: `GitResult`, `run`, `commit_all`, `push`, `pull`, `discard`, `file_log`, `show_version` (D1)
- [x] 2.2 `TextPromptModal` y el flujo de commit (D2)
- [x] 2.3 Push y pull en segundo plano y recarga tras el pull (D3)
- [x] 2.4 Descartar cambios (D4)
- [x] 2.5 Historial del fichero: provider, mensaje y restauración (D5)
- [x] 2.6 Comandos en la paleta

## 3. Tests

- [x] 3.1 `tests/test_git_operations.py` (se saltan sin `git`):
  - funciones de `git.py` con un remoto desnudo;
  - commit (normal, cancelado, pestaña sucia, nada que confirmar);
  - push y pull (con éxito y con error);
  - descartar (confirmar, cancelar, sin seguimiento);
  - historial (restaurar, sin historial, renombrado).

## 4. Documentación

- [x] 4.1 README, AGENTS.md y el punto 10 de §10 del análisis

## 5. Verificación

- [x] 5.1 Puerta completa en verde, comprobando los códigos de salida, y `openspec validate git-operations --strict`
- [x] 5.2 Sondeo en la app real con un repositorio y un remoto temporales
