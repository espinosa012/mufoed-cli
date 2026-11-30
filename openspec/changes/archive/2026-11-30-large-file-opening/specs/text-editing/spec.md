## ADDED Requirements

### Requirement: Extracción de PDF en segundo plano
Al abrir un PDF que no está abierto, el sistema SHALL extraer su texto sin bloquear la interfaz, SHALL avisar con `Reading <nombre>…` y SHALL abrir la pestaña al terminar. Mientras se extrae un PDF, volver a pedirlo MUST NOT lanzar otra extracción ni crear una segunda pestaña.

#### Scenario: La interfaz responde durante la extracción
- **WHEN** el usuario abre `doc.pdf`, cuya extracción tarda, y mientras tanto escribe en otra pestaña
- **THEN** aparece el aviso `Reading doc.pdf…`, lo escrito llega a la otra pestaña antes de que termine la extracción, y al terminar se abre la pestaña `doc.pdf` de solo lectura

#### Scenario: Pedirlo dos veces
- **WHEN** el usuario pide abrir `doc.pdf` dos veces antes de que termine la extracción
- **THEN** el texto se extrae una sola vez y solo existe una pestaña `doc.pdf`
