# Proposal

## Why

En un proyecto con muchas carpetas, encontrar un fichero en el explorador obliga a ir desplegando el árbol. El usuario lo pidió así en `notes/tasklist.md` #15: al escribir, el árbol se filtra en tiempo real; se ve el texto buscado; las coincidencias se marcan en amarillo y conservan sus carpetas ancestro; solo se navega entre ellas, y `Escape` deja el árbol como estaba. Corresponde al punto 4 de §10 del análisis.

## What Changes

- **Filtrar al escribir**:
  - Con el foco en el explorador, escribir un carácter imprimible empieza un filtro. El espacio cuenta solo con un filtro ya activo; si no, sigue desplegando y plegando carpetas.
  - El texto se muestra en el borde superior del explorador: `filter: plan (3)`, con el número de coincidencias.
  - `Backspace` borra el último carácter. Al quedar vacío, el filtro se quita.
- **Lo que se ve con un filtro activo**:
  - solo los ficheros y carpetas cuyo nombre contiene el texto, sin distinguir mayúsculas;
  - las carpetas ancestro de cada coincidencia, desplegadas;
  - la parte coincidente del nombre resaltada en amarillo.

  El cursor se coloca en la primera coincidencia y solo se navega por ese árbol reducido. Elegir un fichero lo abre y el filtro sigue activo.
- **Quitar el filtro (`Esc`)**: el árbol vuelve a como estaba antes de filtrar, con las mismas carpetas desplegadas. El cursor queda en la entrada que estaba seleccionada en el filtro si es visible; si no, en su carpeta visible más cercana.
- Borrar con `Supr` y refrescar el explorador, por ejemplo al guardar un fichero nuevo, mantienen el filtro y lo recalculan.
- **Qué entra en la búsqueda**: lo mismo que lista `quick-open`, es decir, sin entrar en carpetas ocultas, `__pycache__` ni `node_modules`, pero incluyendo también las carpetas.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **El texto del filtro se muestra en el borde superior del propio árbol** y no en un campo aparte. Así el explorador no cambia de disposición ni de ancho.
- **Elegir un fichero no quita el filtro**, para poder abrir varios seguidos.
- **El espacio solo forma parte del filtro si este ya está activo.**

### Fuera de alcance

- Coincidencia difusa: se busca el texto tal cual, como subcadena. La búsqueda difusa por ruta ya la da `Ctrl+O`.
- Filtrar por ruta completa y respetar `.gitignore`.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-explorer`: se añaden "Filtrar el explorador", "Resultados del filtro" y "Quitar el filtro".

## Impact

- **Código**:
  - `src/vg_notebook/ui/widgets/ascii_directory_tree.py`: modo filtro;
  - `FileManager.list_project_files(..., include_dirs=)`.
- **Tests**: un fichero nuevo, `tests/test_sidebar_filter.py`.
