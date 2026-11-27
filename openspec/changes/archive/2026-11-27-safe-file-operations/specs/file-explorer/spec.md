# Spec Delta

## MODIFIED Requirements

### Requirement: Borrado con confirmación
`Delete` sobre una entrada de la barra lateral SHALL pedir confirmación. "Yes" SHALL mover el fichero o directorio (con su contenido) a la papelera del sistema y refrescar el árbol. "No" o `Esc` SHALL cancelar sin cambios. La raíz del explorador MUST NOT poder borrarse.

#### Scenario: Confirmar el borrado
- **WHEN** el usuario pulsa `Delete` sobre `viejo.md` y elige "Yes"
- **THEN** `viejo.md` desaparece del disco y del árbol, está en la papelera del sistema y se muestra "Deleted viejo.md"

#### Scenario: Cancelar el borrado
- **WHEN** el usuario pulsa `Delete` sobre `viejo.md` y luego `Esc`
- **THEN** el fichero sigue existiendo

#### Scenario: Intentar borrar la raíz
- **WHEN** el cursor está sobre la raíz del explorador y el usuario pulsa `Delete`
- **THEN** se muestra un aviso y no se pide confirmación

#### Scenario: Borrar un directorio
- **WHEN** el usuario confirma el borrado del directorio `viejos/`
- **THEN** el directorio y su contenido pasan a la papelera y desaparecen del árbol

## ADDED Requirements

### Requirement: Borrado definitivo si no hay papelera
Si no se puede mover a la papelera (papelera no disponible, volumen sin papelera o permisos), el sistema SHALL mostrar el motivo y preguntar si borrar definitivamente. "Yes" SHALL borrar sin papelera. "No" o `Esc` MUST NOT borrar nada. Si el borrado definitivo también falla, SHALL mostrar el error y conservar el fichero.

#### Scenario: Volumen sin papelera
- **WHEN** el usuario confirma el borrado de `datos.md`, la papelera no está disponible y elige "Yes" en la segunda pregunta
- **THEN** `datos.md` se borra definitivamente y desaparece del árbol

#### Scenario: Rechazar el borrado definitivo
- **WHEN** la papelera no está disponible y el usuario elige "No" en la segunda pregunta
- **THEN** `datos.md` sigue existiendo y su pestaña, si estaba abierta, sigue abierta

### Requirement: Enlaces simbólicos
Borrar un enlace simbólico SHALL borrar solo el enlace, tanto a la papelera como definitivamente. El fichero o directorio al que apunta MUST NOT verse afectado.

#### Scenario: Enlace a un directorio
- **WHEN** el usuario borra `atajo`, un enlace simbólico al directorio `proyecto/`
- **THEN** `atajo` desaparece y `proyecto/` y su contenido siguen intactos

### Requirement: Borrar ficheros abiertos
Tras borrar un fichero, el sistema SHALL cerrar su pestaña si estaba abierta. Tras borrar un directorio, SHALL cerrar las pestañas de todos los ficheros que contenía. Un fichero borrado MUST NOT seguir registrado como abierto, de modo que un fichero nuevo con el mismo nombre se abra en una pestaña nueva.

#### Scenario: Borrar un fichero abierto
- **WHEN** `notas.md` está abierto en una pestaña y el usuario lo borra desde el explorador
- **THEN** la pestaña `notas.md` se cierra

#### Scenario: Borrar un directorio con ficheros abiertos
- **WHEN** `docs/a.md` y `docs/sub/b.md` están abiertos y el usuario borra `docs/`
- **THEN** se cierran ambas pestañas y las demás siguen abiertas

#### Scenario: Recrear un fichero borrado
- **WHEN** el usuario borra `notas.md` (que estaba abierto), crea otro `notas.md` y lo abre
- **THEN** se abre una pestaña nueva con el contenido del fichero nuevo

### Requirement: Aviso de cambios sin guardar al borrar
Si lo que se va a borrar contiene ficheros abiertos con cambios sin guardar, el diálogo de confirmación SHALL indicarlo nombrando esos ficheros. Confirmar el borrado SHALL cerrar esas pestañas descartando los cambios.

#### Scenario: Fichero con cambios
- **WHEN** `notas.md*` tiene cambios sin guardar y el usuario pulsa `Delete` sobre `notas.md`
- **THEN** el diálogo indica que `notas.md` tiene cambios sin guardar, y al elegir "Yes" el fichero va a la papelera y la pestaña se cierra sin preguntar por guardar
