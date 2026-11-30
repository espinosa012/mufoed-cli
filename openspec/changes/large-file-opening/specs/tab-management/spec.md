## ADDED Requirements

### Requirement: Ficheros grandes
Al abrir desde la interfaz un fichero que no es PDF y ocupa más de 2 MB, el sistema SHALL preguntar antes, con el nombre y el tamaño en MB, si abrirlo, avisando de que puede tardar unos segundos. Si el usuario responde que no o pulsa `Esc`, MUST NOT abrirse ninguna pestaña. Restaurar la sesión, recargar un fichero cambiado en disco, recuperar copias de respaldo y restaurar versiones de git MUST NOT preguntar.

#### Scenario: Confirmar un fichero grande
- **WHEN** el usuario selecciona `big.md`, de 5 MB, en el explorador
- **THEN** aparece la pregunta `big.md is 5.0 MB and may take a few seconds to open. Open it?`, y al responder que sí se abre la pestaña `big.md`

#### Scenario: Cancelar
- **WHEN** el usuario selecciona `big.csv`, de 3 MB, y responde que no
- **THEN** no se crea ninguna pestaña

#### Scenario: Fichero pequeño
- **WHEN** el usuario selecciona `notas.md`, de 10 KB
- **THEN** se abre directamente, sin preguntar

#### Scenario: Pedirlo dos veces
- **WHEN** el usuario selecciona `big.md` dos veces mientras la pregunta está abierta
- **THEN** solo hay una pregunta y, tras confirmar, una sola pestaña
