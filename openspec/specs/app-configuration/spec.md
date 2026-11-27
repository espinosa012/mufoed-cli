# app-configuration Specification

## Purpose

Define qué ajustes persiste la aplicación entre sesiones, dónde los guarda, cómo los valida y cómo el usuario puede cambiarlos desde la interfaz.

## Requirements

### Requirement: Fichero de configuración
El sistema SHALL guardar la configuración en `config.json`, dentro del directorio de trabajo desde el que se lanza la aplicación, y SHALL crearlo la primera vez que se guarda un ajuste. El fichero MUST NOT formar parte del repositorio.

#### Scenario: Primer ajuste
- **WHEN** no existe `config.json` y el usuario cambia el delimitador CSV
- **THEN** se crea `config.json` en el directorio de trabajo con el nuevo delimitador

### Requirement: Valores por defecto ante configuración inválida
Si `config.json` no existe, no es JSON válido o no es un objeto, el sistema MUST arrancar con los valores por defecto sin mostrar errores. Por defecto: delimitador `,`, ancho de barra lateral 24 y ningún ancho de columna guardado. Cada campo inválido SHALL sustituirse por su valor por defecto sin afectar a los demás.

#### Scenario: JSON corrupto
- **WHEN** `config.json` contiene `{roto`
- **THEN** la aplicación arranca con delimitador `,` y barra lateral de 24 columnas

#### Scenario: Delimitador inválido
- **WHEN** `config.json` tiene `"csv": {"delimiter": ";;"}` y `"sidebar_width": 30`
- **THEN** el delimitador es `,` y la barra lateral mide 30

### Requirement: Delimitador CSV
El delimitador CSV SHALL ser un único carácter y SHALL usarse para leer y escribir los CSV que se abran después de configurarlo.

#### Scenario: Abrir con punto y coma
- **WHEN** el delimitador configurado es `;` y el usuario abre un fichero con `a;b`
- **THEN** la tabla muestra dos columnas `a` y `b`

### Requirement: Ancho de la barra lateral
El ancho de la barra lateral SHALL guardarse como `sidebar_width`, limitado a entre 12 y 60. Un valor guardado fuera de ese rango SHALL ajustarse al límite más cercano al cargarlo.

#### Scenario: Valor fuera de rango
- **WHEN** `config.json` tiene `"sidebar_width": 200`
- **THEN** la barra lateral arranca con 60 columnas

### Requirement: Anchos de columna por fichero
Los anchos de columna CSV SHALL guardarse en `csv.column_widths`, indexados por la ruta absoluta del fichero, como listas de enteros. Las entradas que no sean listas de enteros SHALL descartarse al cargar.

#### Scenario: Entrada corrupta
- **WHEN** `csv.column_widths` contiene una entrada cuyo valor es `"ancho"`
- **THEN** esa entrada se ignora y el resto se conserva

### Requirement: Modal de ajustes
La paleta de comandos (`Ctrl+P`) SHALL ofrecer el comando "settings", que abre un diálogo para editar el delimitador CSV:
- Si el valor introducido (sin espacios alrededor) no tiene exactamente un carácter, SHALL mostrar un aviso y mantener el diálogo abierto.
- Si es válido, SHALL persistirlo y cerrar el diálogo.
- `Esc` o "Cancel" SHALL cerrar sin cambios.

#### Scenario: Guardar un delimitador válido
- **WHEN** el usuario abre "settings", escribe `;` y pulsa Enter
- **THEN** el diálogo se cierra y `config.json` contiene `"delimiter": ";"`

#### Scenario: Delimitador demasiado largo
- **WHEN** el usuario escribe `;;` y pulsa "Save"
- **THEN** se muestra el aviso "CSV delimiter must be a single character" y el diálogo sigue abierto
