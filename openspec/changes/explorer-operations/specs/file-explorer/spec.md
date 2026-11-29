# Spec Delta

## ADDED Requirements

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
