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
`Alt+Tab` SHALL mover el foco de la barra lateral al editor activo y del editor a la barra lateral.

#### Scenario: Del editor al explorador
- **WHEN** el foco está en un editor y el usuario pulsa `Alt+Tab`
- **THEN** el foco pasa a la barra lateral

### Requirement: Redimensionado con el ratón
Arrastrar el borde derecho de la barra lateral SHALL cambiar su ancho entre 12 y 60 columnas. Al soltar, el ancho SHALL guardarse en la configuración y aplicarse en el siguiente arranque.

#### Scenario: Ensanchar
- **WHEN** el usuario arrastra el borde derecho 10 columnas hacia la derecha desde un ancho de 30
- **THEN** la barra lateral mide 40 columnas y `sidebar_width` vale 40 en la configuración

#### Scenario: Límite máximo
- **WHEN** el usuario arrastra el borde más allá de 60 columnas
- **THEN** el ancho se queda en 60

### Requirement: Borrado con confirmación
`Delete` sobre una entrada de la barra lateral SHALL pedir confirmación. "Yes" SHALL borrar el fichero o directorio (con su contenido) y refrescar el árbol. "No" o `Esc` SHALL cancelar sin cambios. La raíz del explorador MUST NOT poder borrarse.

#### Scenario: Confirmar el borrado
- **WHEN** el usuario pulsa `Delete` sobre `viejo.md` y elige "Yes"
- **THEN** `viejo.md` desaparece del disco y del árbol, y se muestra "Deleted viejo.md"

#### Scenario: Cancelar el borrado
- **WHEN** el usuario pulsa `Delete` sobre `viejo.md` y luego `Esc`
- **THEN** el fichero sigue existiendo

#### Scenario: Intentar borrar la raíz
- **WHEN** el cursor está sobre la raíz del explorador y el usuario pulsa `Delete`
- **THEN** se muestra un aviso y no se pide confirmación

### Requirement: Refresco al crear ficheros
Al guardar por primera vez un fichero dentro de la raíz del explorador, el árbol SHALL refrescarse para mostrarlo.

#### Scenario: Guardar un fichero sin título
- **WHEN** el usuario guarda `untitled-1` como `ideas.md` en la raíz
- **THEN** `ideas.md` aparece en la barra lateral
