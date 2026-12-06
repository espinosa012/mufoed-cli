## MODIFIED Requirements

### Requirement: Fichero de configuración
El sistema SHALL guardar la configuración en `config.json` dentro del directorio de configuración del usuario, y SHALL crear el fichero (y el directorio, si falta) la primera vez que se guarda un ajuste. El directorio de configuración SHALL ser, por orden:
- el valor de la variable de entorno `MUFOED_CLI_CONFIG_DIR`, si está definida y no está vacía;
- si no, `mufoed-cli` dentro de `XDG_CONFIG_HOME`, si está definida, no está vacía y es una ruta absoluta;
- si no, `~/.config/mufoed-cli`, en cualquier sistema operativo.

El directorio desde el que se lanza la app MUST NOT influir en qué configuración se usa: un `config.json` en el directorio de trabajo MUST ignorarse.

#### Scenario: Primer ajuste
- **WHEN** no existe `~/.config/mufoed-cli/config.json`, ninguna de las variables está definida y el usuario cambia el delimitador CSV
- **THEN** se crea `~/.config/mufoed-cli/config.json` con el nuevo delimitador

#### Scenario: Misma configuración en cualquier carpeta
- **WHEN** el usuario cambia el ancho de la barra lateral a 30 lanzando la app en `~/a` y después la lanza en `~/b`
- **THEN** en `~/b` la barra lateral mide 30

#### Scenario: config.json en el directorio de trabajo
- **WHEN** la app se lanza en una carpeta que contiene un `config.json` con `"sidebar_width": 50` y la configuración del usuario no define `sidebar_width`
- **THEN** la barra lateral mide 24 y ese `config.json` no cambia

#### Scenario: XDG_CONFIG_HOME
- **WHEN** `XDG_CONFIG_HOME` es `/tmp/xdg`, `MUFOED_CLI_CONFIG_DIR` no está definida y el usuario cambia un ajuste
- **THEN** el ajuste se guarda en `/tmp/xdg/mufoed-cli/config.json`

#### Scenario: Variable propia
- **WHEN** `MUFOED_CLI_CONFIG_DIR` es `/tmp/vgc` y `XDG_CONFIG_HOME` también está definida
- **THEN** la configuración se lee y se guarda en `/tmp/vgc/config.json`

#### Scenario: XDG_CONFIG_HOME relativa
- **WHEN** `XDG_CONFIG_HOME` es `config` (ruta relativa) y `MUFOED_CLI_CONFIG_DIR` no está definida
- **THEN** se usa `~/.config/mufoed-cli`

## ADDED Requirements

### Requirement: Guardado compartido entre instancias
Al guardar un ajuste, el sistema SHALL partir del `config.json` actual en disco y cambiar solo ese ajuste (en la sesión, solo la carpeta raíz de la instancia; en los anchos CSV, solo el fichero afectado; en los recientes, añadir al principio de la lista en disco), para conservar lo que otra instancia guardó. Si el fichero en disco no es JSON válido, SHALL partir de los valores en memoria.

#### Scenario: Fichero en disco corrupto
- **WHEN** otro programa deja `config.json` como `{roto` y la app cambia el delimitador a `;`
- **THEN** `config.json` es JSON válido con el delimitador `;` y el resto de ajustes que la app tenía en memoria

#### Scenario: Sesiones de dos carpetas
- **WHEN** una instancia en `~/a` y otra en `~/b` están abiertas a la vez, y se sale primero de la de `~/a` y luego de la de `~/b`
- **THEN** `config.json` guarda la sesión de `~/a` y la de `~/b`

#### Scenario: Ajuste de otra instancia
- **WHEN** la instancia A cambia el delimitador a `;` mientras la instancia B está abierta, y después B cambia el ancho de la barra lateral
- **THEN** `config.json` tiene el delimitador `;` y el ancho nuevo

#### Scenario: Recientes de dos instancias
- **WHEN** la instancia A abre `x.md` y después la instancia B, abierta antes, abre `y.md`
- **THEN** los recientes empiezan por `y.md`, seguido de `x.md`
