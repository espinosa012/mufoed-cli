# app-launch Specification

## Purpose

Define cómo se instala y se arranca vg-notebook desde la terminal y cómo interpreta la ruta inicial que recibe como argumento.

## Requirements

### Requirement: Comando de lanzamiento
El sistema SHALL instalarse como un paquete que expone el comando de consola `vg-notebook`, que acepta un argumento opcional de ruta. El script `vg-notebook.sh` del repositorio SHALL lanzar ese mismo comando reenviando los argumentos recibidos.

#### Scenario: Lanzamiento con uv
- **WHEN** el usuario ejecuta `uv run vg-notebook` en la raíz del repositorio
- **THEN** la aplicación arranca en la terminal con la barra lateral, el área de pestañas, la barra de estado y el pie de atajos

#### Scenario: Lanzamiento con el script
- **WHEN** el usuario ejecuta `bash vg-notebook.sh notas.md`
- **THEN** la aplicación arranca exactamente igual que con `uv run vg-notebook notas.md`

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
- **WHEN** el usuario lanza `vg-notebook ~/notas`
- **THEN** el explorador muestra `~/notas` como raíz y no hay pestañas abiertas

### Requirement: Arranque con un fichero existente
Si la ruta inicial es un fichero existente, el sistema SHALL usar su directorio padre como raíz del explorador y SHALL abrir el fichero en una pestaña.

#### Scenario: Ruta de fichero existente
- **WHEN** el usuario lanza `vg-notebook ~/notas/diario.md` y el fichero existe
- **THEN** el explorador muestra `~/notas` y hay una pestaña `diario.md` con el contenido del fichero

### Requirement: Arranque con un fichero inexistente
Si la ruta inicial no existe, el sistema SHALL crear el fichero vacío (y sus directorios padre) y abrirlo en una pestaña. Si no puede crearlo, SHALL notificar el error y arrancar sin abrirlo.

#### Scenario: Fichero nuevo
- **WHEN** el usuario lanza `vg-notebook ~/notas/nueva/idea.md` y la ruta no existe
- **THEN** se crea `~/notas/nueva/idea.md` vacío y se abre en una pestaña

#### Scenario: Fichero que no se puede crear
- **WHEN** la ruta inicial no existe y su directorio no es escribible
- **THEN** la aplicación muestra una notificación de error y arranca sin pestañas
