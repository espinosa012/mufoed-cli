## MODIFIED Requirements

### Requirement: Resultados del filtro
Con un filtro activo, el explorador SHALL mostrar solo los ficheros y carpetas cuyo nombre contiene el texto (sin distinguir mayúsculas), junto con sus carpetas ancestro desplegadas, con la parte coincidente resaltada en negrita con el color `yellow` de la paleta del tema (amarillo por defecto), y SHALL colocar el cursor en la primera coincidencia. No SHALL entrar en carpetas ocultas, `__pycache__` ni `node_modules`. Elegir un fichero SHALL abrirlo sin quitar el filtro.

#### Scenario: Ancestros y resaltado
- **WHEN** existen `notas/2026/plan.md` y `otros/lista.txt` y el usuario filtra por `PLAN`
- **THEN** el árbol muestra `notas`, `2026` y `plan.md`, con `plan` resaltado en amarillo, no muestra `otros` y el cursor está en `plan.md`

#### Scenario: Abrir desde el filtro
- **WHEN** con el cursor en `plan.md` filtrado el usuario pulsa `Enter`
- **THEN** se abre `plan.md` y el filtro sigue activo
