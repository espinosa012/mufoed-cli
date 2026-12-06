## ADDED Requirements

### Requirement: Sin ficheros propios en la carpeta de trabajo
Lanzar la app en una carpeta, usarla y salir MUST NOT crear, modificar ni borrar ficheros en esa carpeta ni en la raíz del explorador, salvo los que el usuario abra y guarde, cree, renombre, mueva o borre, y los que cambien las operaciones de git que pida. La configuración, la sesión, los ficheros recientes, el tema del usuario y las copias de respaldo SHALL guardarse en el directorio de configuración del usuario.

#### Scenario: Sesión sin cambios
- **WHEN** el usuario lanza `mufoed-cli` en `~/proyecto`, abre `notas.md`, cambia el ancho de la barra lateral, escribe sin guardar, espera a la copia de respaldo y sale con `Ctrl+Q` descartando los cambios
- **THEN** el contenido de `~/proyecto` es exactamente el mismo que antes de lanzarla

#### Scenario: Comando global
- **WHEN** el usuario lanza `mufoed-cli` sin argumentos desde `~/proyecto`, fuera del repositorio de mufoed-cli
- **THEN** el explorador muestra `~/proyecto` y la configuración es la del directorio de configuración del usuario
