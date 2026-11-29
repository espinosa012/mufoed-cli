# Spec Delta

## ADDED Requirements

### Requirement: Filtrar el explorador
Con el foco en el explorador, escribir un carácter imprimible SHALL empezar un filtro con ese carácter; el espacio SHALL añadirse solo si ya hay un filtro activo. El borde superior del explorador SHALL mostrar `filter: <texto> (<coincidencias>)`. `Backspace` SHALL borrar el último carácter y, si el texto queda vacío, quitar el filtro.

#### Scenario: Empezar a filtrar
- **WHEN** el foco está en el explorador y el usuario escribe `plan`
- **THEN** el borde superior muestra `filter: plan (1)` si solo `notas/2026/plan.md` coincide

#### Scenario: Borrar hasta vaciar
- **WHEN** con el filtro `p` el usuario pulsa `Backspace`
- **THEN** el filtro se quita y el árbol vuelve a como estaba

### Requirement: Resultados del filtro
Con un filtro activo, el explorador SHALL mostrar solo los ficheros y carpetas cuyo nombre contiene el texto (sin distinguir mayúsculas), junto con sus carpetas ancestro desplegadas, con la parte coincidente resaltada en amarillo, y SHALL colocar el cursor en la primera coincidencia. No SHALL entrar en carpetas ocultas, `__pycache__` ni `node_modules`. Elegir un fichero SHALL abrirlo sin quitar el filtro.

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
