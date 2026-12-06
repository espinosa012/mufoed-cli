# app-launch Specification

## Purpose

Define cómo se instala y se arranca mufoed-cli desde la terminal y cómo interpreta la ruta inicial que recibe como argumento.

## Requirements

### Requirement: Comando de lanzamiento
El sistema SHALL instalarse como un paquete que expone el comando de consola `mufoed-cli`, que acepta un argumento opcional de ruta. El script `mufoed-cli.sh` del repositorio SHALL lanzar ese mismo comando reenviando los argumentos recibidos.

#### Scenario: Lanzamiento con uv
- **WHEN** el usuario ejecuta `uv run mufoed-cli` en la raíz del repositorio
- **THEN** la aplicación arranca en la terminal con la barra lateral, el área de pestañas, la barra de estado y el pie de atajos

#### Scenario: Lanzamiento con el script
- **WHEN** el usuario ejecuta `bash mufoed-cli.sh notas.md`
- **THEN** la aplicación arranca exactamente igual que con `uv run mufoed-cli notas.md`

### Requirement: Versión mínima de Python
El paquete MUST declarar compatibilidad con Python 3.11 o superior y MUST arrancar en cualquier versión de 3.11 a 3.13.

#### Scenario: Arranque en Python 3.11
- **WHEN** la aplicación se instala y lanza con Python 3.11
- **THEN** arranca sin errores de importación

### Requirement: Arranque sin argumentos
Si no se pasa ninguna ruta, el sistema SHALL usar el directorio de trabajo actual como raíz del explorador y SHALL arrancar sin pestañas abiertas.

#### Scenario: Sin ruta
- **WHEN** el usuario lanza la aplicación sin argumentos desde `/home/u/notas`
- **THEN** el explorador muestra `/home/u/notas` y no hay pestañas abiertas

### Requirement: Arranque con un directorio
Si la ruta inicial es un directorio existente, el sistema SHALL usarlo como raíz del explorador sin abrir ninguna pestaña.

#### Scenario: Ruta de directorio
- **WHEN** el usuario lanza `mufoed-cli ~/notas`
- **THEN** el explorador muestra `~/notas` como raíz y no hay pestañas abiertas

### Requirement: Arranque con un fichero existente
Si la ruta inicial es un fichero existente, el sistema SHALL usar su directorio padre como raíz del explorador y SHALL abrir el fichero en una pestaña.

#### Scenario: Ruta de fichero existente
- **WHEN** el usuario lanza `mufoed-cli ~/notas/diario.md` y el fichero existe
- **THEN** el explorador muestra `~/notas` y hay una pestaña `diario.md` con el contenido del fichero

### Requirement: Arranque con un fichero inexistente
Si la ruta inicial no existe, el sistema SHALL crear el fichero vacío (y sus directorios padre) y abrirlo en una pestaña. Si no puede crearlo, SHALL notificar el error y arrancar sin abrirlo.

#### Scenario: Fichero nuevo
- **WHEN** el usuario lanza `mufoed-cli ~/notas/nueva/idea.md` y la ruta no existe
- **THEN** se crea `~/notas/nueva/idea.md` vacío y se abre en una pestaña

#### Scenario: Fichero que no se puede crear
- **WHEN** la ruta inicial no existe y su directorio no es escribible
- **THEN** la aplicación muestra una notificación de error y arranca sin pestañas

### Requirement: Instalador de terminal
El repositorio SHALL incluir `install.sh`, ejecutable con `sh` en macOS, Linux y WSL, que instala el comando `mufoed-cli` para el usuario (sin privilegios de administrador) con `uv tool install`, desde la copia local si el script está en ella o, si no, desde el archivo de GitHub de la referencia indicada. Si falta `uv`, SHALL ofrecer instalarlo y MUST NOT hacerlo sin confirmación (pregunta o `--yes`). En otras plataformas SHALL terminar con error recomendando WSL. `--uninstall` SHALL quitar el comando sin tocar el directorio de configuración.

#### Scenario: Instalación desde la copia local
- **WHEN** el usuario ejecuta `sh install.sh` en una copia del repositorio en macOS con `uv` instalado
- **THEN** se ejecuta `uv tool install --force --python ">=3.11"` con la ruta de la copia y el comando `mufoed-cli` queda disponible

#### Scenario: Instalación remota
- **WHEN** el script se ejecuta fuera de una copia del repositorio con `--ref v0.2.0`
- **THEN** instala desde `https://github.com/espinosa012/mufoed-cli/archive/v0.2.0.tar.gz`

#### Scenario: WSL sin herramienta de portapapeles
- **WHEN** el script se ejecuta en WSL y no encuentra `clip.exe` ni `powershell.exe`
- **THEN** instala igualmente y avisa de que copiar y pegar no funcionará

#### Scenario: Falta uv sin terminal
- **WHEN** `uv` no está en el `PATH`, no hay terminal para preguntar y no se pasó `--yes`
- **THEN** el script termina con error explicando cómo instalar `uv` y no descarga nada

#### Scenario: Plataforma no soportada
- **WHEN** `uname -s` devuelve `MINGW64_NT-10.0`
- **THEN** el script termina con error y recomienda WSL

#### Scenario: Desinstalar
- **WHEN** el usuario ejecuta `sh install.sh --uninstall`
- **THEN** se ejecuta `uv tool uninstall mufoed-cli` y el mensaje indica que la configuración sigue en su carpeta

### Requirement: Opciones de versión y ayuda
`mufoed-cli --version` SHALL imprimir `mufoed-cli <versión>` y `mufoed-cli --help` (o `-h`) SHALL imprimir el uso; ambos SHALL salir con código 0 sin abrir la interfaz ni crear ficheros.

#### Scenario: Versión
- **WHEN** el usuario ejecuta `mufoed-cli --version`
- **THEN** se imprime `mufoed-cli 0.1.0` y no se crea ningún fichero llamado `--version`

### Requirement: Sin ficheros propios en la carpeta de trabajo
Lanzar la app en una carpeta, usarla y salir MUST NOT crear, modificar ni borrar ficheros en esa carpeta ni en la raíz del explorador, salvo los que el usuario abra y guarde, cree, renombre, mueva o borre, y los que cambien las operaciones de git que pida. La configuración, la sesión, los ficheros recientes, el tema del usuario y las copias de respaldo SHALL guardarse en el directorio de configuración del usuario.

#### Scenario: Sesión sin cambios
- **WHEN** el usuario lanza `mufoed-cli` en `~/proyecto`, abre `notas.md`, cambia el ancho de la barra lateral, escribe sin guardar, espera a la copia de respaldo y sale con `Ctrl+Q` descartando los cambios
- **THEN** el contenido de `~/proyecto` es exactamente el mismo que antes de lanzarla

#### Scenario: Comando global
- **WHEN** el usuario lanza `mufoed-cli` sin argumentos desde `~/proyecto`, fuera del repositorio de mufoed-cli
- **THEN** el explorador muestra `~/proyecto` y la configuración es la del directorio de configuración del usuario
