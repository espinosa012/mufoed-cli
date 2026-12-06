## ADDED Requirements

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
