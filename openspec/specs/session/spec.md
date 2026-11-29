# session Specification

## Purpose

Define cómo se recuerdan entre ejecuciones los ficheros abiertos de cada carpeta y los ficheros usados recientemente.

## Requirements

### Requirement: Guardar la sesión al salir
Al salir con `Ctrl+Q`, una vez resueltos los cambios sin guardar, la aplicación SHALL guardar en `config.json`, para la carpeta raíz, los ficheros abiertos en orden, la pestaña activa y la posición del cursor de cada fichero de texto. Las pestañas sin nombre MUST NOT guardarse. Si la salida se cancela, MUST NOT guardarse nada.

#### Scenario: Salir con dos ficheros
- **WHEN** están abiertos `a.md` (cursor en la línea 3, columna 2) y `b.csv`, con `b.csv` activo, y el usuario pulsa `Ctrl+Q`
- **THEN** `config.json` guarda para esa carpeta `a.md` con su cursor y `b.csv`, con `b.csv` como pestaña activa

#### Scenario: Pestaña sin nombre
- **WHEN** hay una pestaña `untitled-1` vacía y el usuario sale
- **THEN** la sesión guardada no la incluye

### Requirement: Restaurar la sesión
Al arrancar sin un fichero como argumento, la aplicación SHALL reabrir los ficheros de la sesión de la carpeta raíz que sigan existiendo, en el mismo orden, con el cursor de cada fichero de texto y la misma pestaña activa. Los que ya no existen SHALL saltarse sin avisar. Al arrancar con un fichero como argumento SHALL abrir solo ese.

#### Scenario: Volver a abrir
- **WHEN** la sesión guardada tiene `a.md` (línea 3, columna 2) y `b.csv` activo, y el usuario arranca vg-notebook en esa carpeta
- **THEN** están abiertos `a.md` y `b.csv`, en ese orden, `b.csv` está activo y el cursor de `a.md` está en la línea 3, columna 2

#### Scenario: Fichero borrado
- **WHEN** `a.md` se borró después de salir
- **THEN** al arrancar solo se abre `b.csv`

#### Scenario: Arrancar con un fichero
- **WHEN** el usuario arranca con `vg-notebook c.md` en esa carpeta
- **THEN** solo está abierto `c.md`

### Requirement: Ficheros recientes
Cada fichero abierto, o guardado con nombre, SHALL pasar al principio de una lista de como mucho 20 ficheros recientes en `config.json`. El comando "open recent" de la paleta SHALL mostrar los recientes que existen, del más reciente al más antiguo, con búsqueda difusa, y elegir uno SHALL abrirlo.

#### Scenario: Abrir un reciente
- **WHEN** el usuario abrió `a.md` y luego `b.md`, y elige "open recent"
- **THEN** la lista muestra `b.md` antes que `a.md`, y elegir `a.md` lo abre
