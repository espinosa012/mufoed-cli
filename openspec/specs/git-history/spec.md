# git-history Specification

## Purpose

Mostrar el historial del repositorio y de un fichero, al estilo de la ventana Git Log de JetBrains: commits con su grafo, autores, referencias, merges y pull requests, con filtros, detalles y los ficheros que cambió cada commit.

## Requirements

### Requirement: Abrir el historial del repositorio
El comando "git log" SHALL abrir a pantalla completa el historial del repositorio de la raíz del explorador, con los commits de todas las ramas del más reciente al más antiguo (como máximo 1000). Fuera de un repositorio SHALL avisar con `Not in a git repository`; en un repositorio sin commits ni cambios, con `No history`. `Esc` SHALL cerrar la pantalla y devolver el foco al editor.

#### Scenario: Abrir y cerrar
- **WHEN** el repositorio tiene tres commits y el usuario elige "git log"
- **THEN** aparece la pantalla del historial con los tres commits, el más reciente arriba, y al pulsar `Esc` se vuelve al editor

#### Scenario: Sin repositorio
- **WHEN** la raíz no está en un repositorio git y el usuario elige "git log"
- **THEN** aparece `Not in a git repository` y no se abre ninguna pantalla

### Requirement: Columnas de cada commit
Cada commit SHALL mostrar en una fila el grafo de ramas tal como lo dibuja git (con un color por rama), el asunto del mensaje, sus referencias (`HEAD`, ramas locales y remotas, etiquetas) delante del asunto, el nombre del autor, la fecha (`AAAA-MM-DD HH:MM`) y el hash corto. Las líneas del grafo que unen commits SHALL mostrarse junto al commit anterior, sin filas propias.

#### Scenario: Autor y referencias
- **WHEN** el último commit de `main` lo hizo `Ana` con el mensaje `notas de hoy` y tiene la etiqueta `v1`
- **THEN** su fila muestra `HEAD -> main`, `v1`, `notas de hoy`, `Ana` y su hash corto

#### Scenario: Grafo con un merge
- **WHEN** la rama `idea` se fusionó en `main` con un commit de merge
- **THEN** el grafo muestra las dos líneas que se separan y se unen en el commit de merge

### Requirement: Merges y pull requests
Los commits con más de un padre SHALL marcarse como merge. Un asunto `Merge pull request #N from <rama>` o que termina en `(#N)` SHALL mostrar la etiqueta `PR #N`.

#### Scenario: Pull request fusionado
- **WHEN** un commit tiene el asunto `Merge pull request #12 from ana/idea`
- **THEN** su fila muestra `PR #12` y se marca como merge

#### Scenario: Pull request con squash
- **WHEN** un commit tiene el asunto `Añade el índice (#7)`
- **THEN** su fila muestra `PR #7`

### Requirement: Filtros del historial
Escribir en el filtro SHALL dejar solo los commits cuyo asunto, autor, hash, referencias o `PR #N` contienen el texto, sin distinguir mayúsculas. `b` SHALL alternar entre todas las ramas y solo la rama actual, y `m` entre todos los commits y solo merges y PRs. La cabecera SHALL indicar el alcance y cuántos commits se ven.

#### Scenario: Filtrar por autor
- **WHEN** hay commits de `Ana` y de `Luis` y el usuario escribe `ana` en el filtro
- **THEN** solo se ven los commits de `Ana`

#### Scenario: Solo la rama actual
- **WHEN** la rama `idea` tiene un commit que no está en `main`, la rama actual es `main` y el usuario pulsa `b`
- **THEN** ese commit deja de verse y la cabecera indica `current branch`

#### Scenario: Solo merges y PRs
- **WHEN** el usuario pulsa `m`
- **THEN** solo se ven los commits de merge y los que tienen `PR #N`

### Requirement: Detalles del commit seleccionado
Al seleccionar un commit, un panel SHALL mostrar su hash completo, el autor con su correo y fecha, el *committer* si es otro, los padres, las referencias, el mensaje completo y la lista de ficheros que cambió respecto a su primer padre, cada uno con su estado (`M`, `A`, `D`, `R`) y su ruta.

#### Scenario: Ficheros de un commit
- **WHEN** el commit seleccionado modificó `notas/plan.md` y añadió `idea.md`
- **THEN** el panel muestra el mensaje completo y la lista `M notas/plan.md`, `A idea.md`

### Requirement: Cambios locales en el historial
Si el repositorio tiene cambios sin commit, la primera fila del historial SHALL ser `Local changes` con el número de ficheros, y al seleccionarla el panel SHALL listar esos ficheros con su estado (incluidos los borrados y los no seguidos).

#### Scenario: Fichero modificado sin commit
- **WHEN** `notas/plan.md` está modificado y el usuario abre "git log"
- **THEN** la primera fila es `Local changes (1 file)` y al seleccionarla se ve `M notas/plan.md`

### Requirement: Abrir el diff de un fichero desde el historial
Elegir un fichero de la lista con `Enter` SHALL abrir el visor de diff a pantalla partida: para un commit, entre su primer padre y el commit; para `Local changes`, entre `HEAD` y el disco. Al cerrar el visor SHALL volverse al historial con la misma selección.

#### Scenario: Diff de un fichero de un commit
- **WHEN** el usuario selecciona un commit, pasa a su lista de ficheros y pulsa `Enter` sobre `notas/plan.md`
- **THEN** se abre el visor con la versión del padre a la izquierda y la del commit a la derecha, y `Esc` vuelve al historial

### Requirement: Historial del fichero actual
El comando "git log (current file)" SHALL abrir la misma pantalla con solo los commits que tocaron el fichero de la pestaña activa, siguiendo renombrados. Sin historial SHALL avisar con `No history for <nombre>`; si la pestaña no tiene fichero, con `The current tab has no file`.

#### Scenario: Historial de un fichero
- **WHEN** `plan.md` tiene dos commits de un repositorio con cinco y el usuario elige "git log (current file)" con su pestaña activa
- **THEN** la pantalla muestra solo esos dos commits y la cabecera nombra `plan.md`

### Requirement: Navegación con teclado del historial
La pantalla SHALL manejarse solo con teclado: flechas, `PgUp`/`PgDn`, `Home`/`End` en la tabla; `Tab` para pasar entre filtro, tabla y lista de ficheros; `/` para ir al filtro; `Enter` en la tabla para ir a la lista de ficheros del commit. Una barra de ayuda SHALL mostrar estas teclas.

#### Scenario: De la tabla a los ficheros
- **WHEN** la tabla tiene el foco sobre un commit y el usuario pulsa `Enter`
- **THEN** el foco pasa a la lista de ficheros de ese commit
