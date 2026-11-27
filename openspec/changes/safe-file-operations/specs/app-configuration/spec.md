# Spec Delta

## ADDED Requirements

### Requirement: Escritura atómica de la configuración
Guardar `config.json` MUST reemplazarlo de forma atómica: si la escritura falla a mitad, `config.json` SHALL conservar íntegro su contenido anterior y la aplicación SHALL seguir funcionando con los valores que tiene en memoria.

#### Scenario: Fallo al guardar un ajuste
- **WHEN** guardar `config.json` falla a mitad de escritura al cambiar el ancho de la barra lateral
- **THEN** `config.json` conserva exactamente su contenido anterior y la aplicación no se cierra
