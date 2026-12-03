# file-explorer Specification

## Purpose

Define la barra lateral de exploración de ficheros: qué muestra, cómo se abre un fichero desde ella, cómo se muestra u oculta, cómo se redimensiona y cómo se borran entradas.

## Requirements

### Requirement: Árbol de ficheros con iconos ASCII
La barra lateral SHALL mostrar el árbol de la raíz del explorador usando solo caracteres ASCII: `[>] ` para directorios plegados, `[+] ` para directorios desplegados y sin icono para ficheros.

#### Scenario: Desplegar un directorio
- **WHEN** el usuario despliega el directorio `docs` en la barra lateral
- **THEN** su icono pasa de `[>] ` a `[+] ` y se listan sus entradas

### Requirement: Abrir desde el explorador
Seleccionar un fichero en la barra lateral SHALL abrirlo según las reglas de `tab-management`.

#### Scenario: Seleccionar un fichero
- **WHEN** el usuario pulsa Enter sobre `notas.md` en la barra lateral
- **THEN** `notas.md` se abre o se activa en una pestaña

### Requirement: Mostrar y ocultar la barra lateral
`Ctrl+B` SHALL alternar la visibilidad de la barra lateral.

#### Scenario: Ocultar y volver a mostrar
- **WHEN** el usuario pulsa `Ctrl+B` dos veces
- **THEN** la barra lateral se oculta y vuelve a mostrarse

### Requirement: Cambio de foco
`Alt+Tab` (`Option+Tab` en macOS) y el comando "toggle focus" SHALL mover el foco de la barra lateral al editor activo y del editor a la barra lateral.

#### Scenario: Del editor al explorador
- **WHEN** el foco está en un editor y el usuario pulsa `Alt+Tab`
- **THEN** el foco pasa a la barra lateral

#### Scenario: Del explorador al editor desde la paleta
- **WHEN** el foco está en la barra lateral y el usuario elige "toggle focus" en la paleta
- **THEN** el foco pasa al editor activo

### Requirement: Redimensionado con el ratón
Arrastrar el borde derecho de la barra lateral SHALL cambiar su ancho entre 12 y 60 columnas. Al soltar, el ancho SHALL guardarse en la configuración y aplicarse en el siguiente arranque.

#### Scenario: Ensanchar
- **WHEN** el usuario arrastra el borde derecho 10 columnas hacia la derecha desde un ancho de 30
- **THEN** la barra lateral mide 40 columnas y `sidebar_width` vale 40 en la configuración

#### Scenario: Límite máximo
- **WHEN** el usuario arrastra el borde más allá de 60 columnas
- **THEN** el ancho se queda en 60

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

### Requirement: Refresco al crear ficheros
Al guardar por primera vez un fichero dentro de la raíz del explorador, el árbol SHALL refrescarse para mostrarlo.

#### Scenario: Guardar un fichero sin título
- **WHEN** el usuario guarda `untitled-1` como `ideas.md` en la raíz
- **THEN** `ideas.md` aparece en la barra lateral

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

### Requirement: Filtrar el explorador
Con el foco en el explorador, escribir un carácter imprimible SHALL empezar un filtro con ese carácter; el espacio SHALL añadirse solo si ya hay un filtro activo. El borde superior del explorador SHALL mostrar `filter: <texto> (<coincidencias>)`. `Backspace` SHALL borrar el último carácter y, si el texto queda vacío, quitar el filtro.

#### Scenario: Empezar a filtrar
- **WHEN** el foco está en el explorador y el usuario escribe `plan`
- **THEN** el borde superior muestra `filter: plan (1)` si solo `notas/2026/plan.md` coincide

#### Scenario: Borrar hasta vaciar
- **WHEN** con el filtro `p` el usuario pulsa `Backspace`
- **THEN** el filtro se quita y el árbol vuelve a como estaba

### Requirement: Resultados del filtro
Con un filtro activo, el explorador SHALL mostrar solo los ficheros y carpetas cuyo nombre contiene el texto (sin distinguir mayúsculas), junto con sus carpetas ancestro desplegadas, con la parte coincidente resaltada en negrita con el color `yellow` de la paleta del tema (amarillo por defecto), y SHALL colocar el cursor en la primera coincidencia. No SHALL entrar en carpetas ocultas, `__pycache__` ni `node_modules`. Elegir un fichero SHALL abrirlo sin quitar el filtro.

#### Scenario: Ancestros y resaltado
- **WHEN** existen `notas/2026/plan.md` y `otros/lista.txt` y el usuario filtra por `PLAN`
- **THEN** el árbol muestra `notas`, `2026` y `plan.md`, con `plan` resaltado en amarillo, no muestra `otros` y el cursor está en `plan.md`

#### Scenario: Abrir desde el filtro
- **WHEN** con el cursor en `plan.md` filtrado el usuario pulsa `Enter`
- **THEN** se abre `plan.md` y el filtro sigue activo

### Requirement: Quitar el filtro
`Esc` en el explorador con un filtro activo SHALL quitarlo y dejar el árbol como estaba antes de filtrar, con las mismas carpetas desplegadas. El cursor SHALL quedar en la entrada seleccionada en el filtro si es visible, o en su carpeta visible más cercana. Refrescar el explorador con un filtro activo SHALL recalcular el filtro en lugar de quitarlo.

#### Scenario: Volver al árbol original
- **WHEN** la carpeta `otros` estaba desplegada, el usuario filtra por `plan` y pulsa `Esc`
- **THEN** el borde superior ya no muestra el filtro, `otros` sigue desplegada y `notas` sigue plegada

### Requirement: Crear desde el explorador
En el explorador, `F4` (o el comando "new file in explorer") SHALL pedir un nombre prerrellenado con la carpeta seleccionada, o la del fichero seleccionado, y crear un fichero vacío con las carpetas intermedias que falten, abrirlo y refrescar el explorador. `F7` (o "new folder") SHALL hacer lo mismo creando una carpeta. Si el destino ya existe MUST NOT cambiar nada y SHALL avisar.

#### Scenario: Nuevo fichero en una carpeta
- **WHEN** el cursor del explorador está en la carpeta `notas`, el usuario pulsa `F4`, completa `notas/2026/plan.md` y pulsa `Enter`
- **THEN** existe `notas/2026/plan.md` vacío y está abierto en una pestaña

#### Scenario: Ya existe
- **WHEN** el usuario intenta crear `notas` y ya existe
- **THEN** aparece un aviso y nada cambia

### Requirement: Renombrar o mover
En el explorador, `F2` (o el comando "rename or move") SHALL pedir la nueva ruta de la entrada seleccionada, prerrellenada con la actual y relativa a la raíz, y moverla allí. Las pestañas abiertas de ese fichero, o de ficheros dentro de esa carpeta, SHALL pasar a la nueva ruta conservando sus cambios sin guardar. Si el destino ya existe, si es una carpeta dentro de sí misma o si la entrada es la raíz, MUST NOT cambiar nada y SHALL avisar.

#### Scenario: Renombrar un fichero abierto con cambios
- **WHEN** `a.md` está abierto con cambios sin guardar y el usuario lo renombra a `docs/b.md`
- **THEN** existe `docs/b.md`, no existe `a.md`, la pestaña se llama `b.md*` y conserva el texto editado

#### Scenario: Mover una carpeta con ficheros abiertos
- **WHEN** `notas/plan.md` está abierto y el usuario mueve `notas` a `archivo/notas`
- **THEN** la pestaña de `plan.md` apunta a `archivo/notas/plan.md`, y guardarla escribe ahí

#### Scenario: Carpeta dentro de sí misma
- **WHEN** el usuario intenta mover `notas` a `notas/sub`
- **THEN** aparece un aviso y nada cambia

### Requirement: Ancho con el teclado
Con el foco en el explorador, `Ctrl+→` SHALL ensancharlo 2 columnas y `Ctrl+←` SHALL estrecharlo 2, entre 12 y 60. El nuevo ancho SHALL guardarse en `config.json` como al redimensionar con el ratón.

#### Scenario: Ensanchar y reabrir
- **WHEN** el explorador mide 24, el usuario pulsa `Ctrl+→` dos veces y vuelve a arrancar la aplicación
- **THEN** el explorador mide 28

#### Scenario: Límite
- **WHEN** el explorador mide 12 y el usuario pulsa `Ctrl+←`
- **THEN** sigue midiendo 12
