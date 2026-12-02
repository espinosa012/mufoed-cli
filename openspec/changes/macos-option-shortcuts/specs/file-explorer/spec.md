# Spec Delta

## MODIFIED Requirements

### Requirement: Cambio de foco
`Alt+Tab` (`Option+Tab` en macOS) y el comando "toggle focus" SHALL mover el foco de la barra lateral al editor activo y del editor a la barra lateral.

#### Scenario: Del editor al explorador
- **WHEN** el foco está en un editor y el usuario pulsa `Alt+Tab`
- **THEN** el foco pasa a la barra lateral

#### Scenario: Del explorador al editor desde la paleta
- **WHEN** el foco está en la barra lateral y el usuario elige "toggle focus" en la paleta
- **THEN** el foco pasa al editor activo
