# Spec Delta

## ADDED Requirements

### Requirement: Vista previa rápida
La vista previa completa y la dividida SHALL mostrarse sin un retraso apreciable aunque el Markdown tenga cientos de bloques (títulos, párrafos, ítems de lista, celdas). Su coste SHALL crecer con el tamaño del texto, no con el número de bloques. Lo mismo vale para cada refresco de la vista dividida.

#### Scenario: Abrir la vista previa de un Markdown con muchas listas
- **WHEN** el usuario pulsa `Ctrl+T` en un `.md` con 1000 ítems de lista
- **THEN** la vista previa renderizada se ve en menos de 1 s

#### Scenario: Refrescar la vista dividida de un Markdown largo
- **WHEN** con la vista dividida de un `.md` con 1000 ítems de lista el usuario escribe un carácter
- **THEN** la vista previa muestra el cambio en menos de 1 s desde que vence la pausa de 0,3 s

## MODIFIED Requirements

### Requirement: Acciones durante la vista previa
Con la vista previa visible, guardar y cerrar SHALL funcionar como en el texto. `Ctrl+F`, `Ctrl+R` y `Ctrl+G` SHALL avisar de que hay que volver al texto y MUST NOT abrir la barra de búsqueda ni el diálogo. Los enlaces de la vista previa MUST NOT abrir el navegador; SHALL mostrarse con su texto y, a continuación, su URL entre paréntesis.

#### Scenario: Guardar desde la vista previa
- **WHEN** el usuario edita un `.md`, pasa a la vista previa y pulsa `Ctrl+S`
- **THEN** el fichero se guarda con el texto editado

#### Scenario: Buscar en la vista previa
- **WHEN** con la vista previa visible el usuario pulsa `Ctrl+F`
- **THEN** aparece un aviso y no se abre la barra de búsqueda

#### Scenario: Ver un enlace
- **WHEN** el usuario abre la vista previa de un `.md` con `[x](https://example.com)` y hace clic en el enlace
- **THEN** se ve `x (https://example.com)` y no se abre el navegador
