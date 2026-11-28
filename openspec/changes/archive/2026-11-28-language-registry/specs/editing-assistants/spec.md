# Spec Delta

## MODIFIED Requirements

### Requirement: Auto-cierre de pares
Sin selección, escribir un carácter de apertura del conjunto de pares del fichero SHALL insertar también el de cierre correspondiente y dejar el cursor entre ambos:
- En prosa (ficheros Markdown y ficheros sin lenguaje reconocido): `(`, `[`, `{` y `"`.
- En código (el resto de lenguajes, como JSON, Python, shell o env): `(`, `[`, `{`, `"` y `'`.

Una comilla escrita justo después de una letra o un número MUST NOT auto-cerrarse. Esto aplica salvo que una asistencia específica del lenguaje lo sustituya.

#### Scenario: Paréntesis
- **WHEN** el usuario escribe `(` en una línea vacía de un `.txt`
- **THEN** la línea queda `()` con el cursor entre los dos caracteres

#### Scenario: Apóstrofo en Markdown
- **WHEN** el usuario escribe `don't` en un `.md`
- **THEN** la línea queda exactamente `don't`

#### Scenario: Comilla simple en código
- **WHEN** el usuario escribe `'` en una línea vacía de un `.py`
- **THEN** la línea queda `''` con el cursor entre las dos comillas

#### Scenario: Comilla tras una letra
- **WHEN** el usuario escribe `it's` en un `.py`
- **THEN** la línea queda exactamente `it's`

## ADDED Requirements

### Requirement: Saltar el carácter de cierre
Sin selección, escribir `)`, `]`, `}`, `"` o `'` cuando ese mismo carácter está justo a la derecha del cursor SHALL mover el cursor por encima de él en lugar de insertar otro.

#### Scenario: Cerrar un paréntesis auto-insertado
- **WHEN** el usuario escribe `(`, después `a` y después `)` en un `.txt`
- **THEN** la línea queda `(a)` con el cursor al final

#### Scenario: Cerrar una comilla a mano
- **WHEN** en un `.md` la línea es `"hola"` con el cursor antes de la comilla final y el usuario escribe `"`
- **THEN** la línea sigue siendo `"hola"` y el cursor queda al final
