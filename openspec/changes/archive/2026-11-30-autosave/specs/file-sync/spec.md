# Spec Delta

## ADDED Requirements

### Requirement: Autoguardado
Si `config.json` tiene `autosave_seconds` mayor que 0 (con un mínimo de 2), la aplicación SHALL guardar en silencio, cada ese número de segundos, las pestañas con nombre, con cambios sin guardar y que no sean de solo lectura. MUST NOT autoguardar un fichero que haya cambiado en disco desde la última vez que la app lo leyó o guardó, ni hacerlo mientras haya un diálogo abierto. Por defecto el autoguardado SHALL estar desactivado.

#### Scenario: Autoguardar
- **WHEN** `autosave_seconds` vale 5 y el usuario edita `a.md` y espera
- **THEN** `a.md` se guarda con el texto editado y la pestaña deja de estar marcada como sin guardar

#### Scenario: Sin nombre o desactivado
- **WHEN** hay una pestaña `untitled-1` con texto, o `autosave_seconds` vale 0
- **THEN** no se guarda nada

#### Scenario: Cambiado en disco
- **WHEN** `a.md` tiene cambios sin guardar y otro programa lo modificó en disco
- **THEN** el autoguardado no lo escribe
