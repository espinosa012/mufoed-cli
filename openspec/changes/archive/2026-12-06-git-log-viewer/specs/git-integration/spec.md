# Spec Delta

## MODIFIED Requirements

### Requirement: Diff del fichero actual
El comando "git diff" SHALL abrir el visor de diff a pantalla partida del fichero de la pestaña activa, con la versión de `HEAD` a la izquierda y el texto de la pestaña a la derecha, incluidos los cambios sin guardar; un fichero sin seguimiento SHALL mostrarse entero como añadido. Sin cambios SHALL avisar con `No changes in <nombre>`; fuera de un repositorio, con `Not in a git repository`. `Esc` SHALL cerrar el visor.

#### Scenario: Ver el diff
- **WHEN** `plan.md` tiene una línea cambiada y el usuario elige "git diff" con su pestaña activa
- **THEN** se abre el visor con la línea antigua a la izquierda y la nueva a la derecha, marcadas como modificadas

#### Scenario: Cambios sin guardar
- **WHEN** el usuario cambia `dos` por `DOS` en la pestaña de `plan.md` sin guardar y elige "git diff"
- **THEN** el visor muestra `DOS` a la derecha

#### Scenario: Sin cambios
- **WHEN** el fichero activo no tiene cambios
- **THEN** aparece `No changes in plan.md` y no se abre ningún visor
