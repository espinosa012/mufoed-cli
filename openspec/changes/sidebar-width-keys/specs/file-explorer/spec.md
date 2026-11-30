# Spec Delta

## ADDED Requirements

### Requirement: Ancho con el teclado
Con el foco en el explorador, `Ctrl+→` SHALL ensancharlo 2 columnas y `Ctrl+←` SHALL estrecharlo 2, entre 12 y 60. El nuevo ancho SHALL guardarse en `config.json` como al redimensionar con el ratón.

#### Scenario: Ensanchar y reabrir
- **WHEN** el explorador mide 24, el usuario pulsa `Ctrl+→` dos veces y vuelve a arrancar la aplicación
- **THEN** el explorador mide 28

#### Scenario: Límite
- **WHEN** el explorador mide 12 y el usuario pulsa `Ctrl+←`
- **THEN** sigue midiendo 12
