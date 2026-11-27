# Spec Delta

## MODIFIED Requirements

### Requirement: Delimitador CSV
El delimitador CSV configurado SHALL ser un único carácter (el tabulador incluido). Es el delimitador **por defecto**: se usa al abrir un CSV cuyo delimitador no se puede detectar del contenido y para los CSV nuevos. MUST NOT cambiar el delimitador de los CSV ya abiertos.

#### Scenario: Abrir con punto y coma
- **WHEN** el delimitador configurado es `;` y el usuario abre un fichero con `a;b`
- **THEN** la tabla muestra dos columnas `a` y `b`

#### Scenario: Valor por defecto en un fichero de una columna
- **WHEN** el delimitador configurado es `|` y el usuario abre un fichero que solo tiene una columna
- **THEN** ese fichero usa `|` como delimitador al guardarse

### Requirement: Modal de ajustes
La paleta de comandos (`Ctrl+P`) SHALL ofrecer el comando "settings", que abre un diálogo para editar el delimitador CSV por defecto:
- El diálogo SHALL mostrar el tabulador como `\t` y SHALL aceptar `\t` escrito como valor para indicarlo.
- Cualquier otro valor (sin espacios alrededor) que no tenga exactamente un carácter SHALL producir un aviso y mantener el diálogo abierto.
- Si es válido, SHALL persistirlo y cerrar el diálogo.
- `Esc` o "Cancel" SHALL cerrar sin cambios.

#### Scenario: Guardar un delimitador válido
- **WHEN** el usuario abre "settings", escribe `;` y pulsa Enter
- **THEN** el diálogo se cierra y `config.json` contiene `"delimiter": ";"`

#### Scenario: Delimitador demasiado largo
- **WHEN** el usuario escribe `;;` y pulsa "Save"
- **THEN** se muestra el aviso "CSV delimiter must be a single character" y el diálogo sigue abierto

#### Scenario: Tabulador
- **WHEN** el usuario escribe `\t` y pulsa Enter
- **THEN** el diálogo se cierra, el delimitador por defecto pasa a ser el tabulador y, al volver a abrir "settings", el campo muestra `\t`
