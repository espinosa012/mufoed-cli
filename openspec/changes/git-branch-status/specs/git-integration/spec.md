# Spec Delta

## ADDED Requirements

### Requirement: Rama activa en la barra de estado
Dentro de un repositorio, la barra de estado SHALL terminar con `git: <rama>`, seguido de `↑N` si la rama tiene N commits por delante de su rama remota y de `↓M` si tiene M por detrás. Sin commits SHALL mostrar `(no commits)` tras el nombre; en *detached HEAD*, el hash corto entre paréntesis. SHALL actualizarse junto con las marcas del explorador y mostrarse aunque no haya pestañas. Fuera de un repositorio MUST NOT mostrarse.

#### Scenario: Rama con commits por subir
- **WHEN** la rama `main` tiene 2 commits que no están en `origin/main`
- **THEN** la barra de estado termina con `git: main ↑2`

#### Scenario: Tras un commit
- **WHEN** la rama está al día con el remoto y el usuario hace "git commit"
- **THEN** la barra pasa de `git: main` a `git: main ↑1`

#### Scenario: Sin repositorio
- **WHEN** la raíz no está en un repositorio git
- **THEN** la barra de estado no muestra `git:`

### Requirement: Lista de ficheros cambiados
El comando "git changes" SHALL listar en la paleta los ficheros cambiados del repositorio que existen en disco, cada uno con su marca y su ruta relativa (`M notas/plan.md`), y permitir filtrarlos escribiendo. Elegir uno SHALL abrirlo, o activar su pestaña si ya estaba abierto. Sin cambios SHALL avisar con `No changes`; fuera de un repositorio, con `Not in a git repository`.

#### Scenario: Abrir un fichero cambiado
- **WHEN** `notas/plan.md` está modificado y el usuario elige "git changes" y luego `M notas/plan.md`
- **THEN** `plan.md` se abre en una pestaña

#### Scenario: Sin cambios
- **WHEN** el repositorio no tiene cambios y el usuario elige "git changes"
- **THEN** aparece `No changes` y no se abre la lista
