# quick-open Specification

## Purpose

Define cómo se abre un fichero del proyecto buscándolo por su ruta, sin recorrer el explorador.

## Requirements

### Requirement: Abrir con búsqueda difusa
`Ctrl+O` (o el comando "open file") SHALL mostrar una paleta de ficheros con búsqueda difusa sobre la ruta relativa a la raíz del explorador. Sin texto SHALL listar los ficheros por orden alfabético de ruta. Elegir uno SHALL abrirlo igual que desde el explorador; si ya está abierto SHALL enfocar su pestaña sin duplicarla.

#### Scenario: Abrir por un trozo del nombre
- **WHEN** existe `notas/2026/plan.md` bajo la raíz y el usuario pulsa `Ctrl+O`, escribe `plan` y pulsa `Enter`
- **THEN** se abre una pestaña con `plan.md`

#### Scenario: Fichero ya abierto
- **WHEN** `plan.md` ya está abierto en otra pestaña y el usuario lo elige en la paleta de ficheros
- **THEN** se activa su pestaña y no se crea otra

### Requirement: Ficheros listados
La paleta de ficheros SHALL incluir los ficheros bajo la raíz del explorador, incluidos los ocultos (`.env`), y MUST NOT incluir los que están dentro de carpetas ocultas, de `__pycache__` o de `node_modules`. MUST NOT seguir enlaces simbólicos a carpetas. SHALL listar como mucho 20 000 ficheros.

#### Scenario: Carpetas excluidas
- **WHEN** la raíz contiene `.env`, `src/app.py`, `.git/config` y `src/__pycache__/app.pyc`
- **THEN** la paleta lista `.env` y `src/app.py`, y no lista los otros dos
