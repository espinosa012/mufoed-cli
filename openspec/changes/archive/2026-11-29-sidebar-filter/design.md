# Design

## Context

- `AsciiDirectoryTree(DirectoryTree)` carga las carpetas de forma diferida. Al desplegar un nodo, `DirectoryTree` lo pone en la cola de carga solo si `node.data.loaded` es `False`.
- `DirEntry(path, loaded)` es público en `textual.widgets.directory_tree`.
- `reload_node(node)` recarga desde disco las carpetas que estaban desplegadas, buscándolas por ruta, y recoloca el cursor en la ruta resaltada o en su ancestro visible más cercano.
- `Tree` solo tiene bindings para `enter`, `space`, flechas y `shift+…`, así que las letras le llegan libres a `on_key`.
- La app refresca el explorador con `sidebar.reload()` (`_refresh_sidebar`), tras guardar un fichero nuevo y tras borrar.
- Tras `quick-open`, `FileManager.list_project_files` ya poda las carpetas ocultas y las ruidosas.

## Goals / Non-Goals

**Goals**
- Filtrar en tiempo real.
- Ancestros visibles y resaltado.
- Restaurar el árbol exacto al salir.

**Non-Goals**
- Coincidencia difusa, `.gitignore` y filtro por ruta.

## Decisions

### D1. Listado con carpetas
`list_project_files(root, *, limit, include_dirs=False)`. Con `include_dirs=True` también devuelve las carpetas no podadas, salvo la raíz. El límite cuenta las entradas.

### D2. Estado del filtro en `AsciiDirectoryTree`
El árbol guarda:

- `_filter: str`;
- `_entries: list[Path] | None`, la lista calculada al empezar el filtro y al refrescar;
- `_restore_open: set[Path]`, las carpetas desplegadas al empezar, recogidas con el mismo recorrido que usa `_reload`.

Expone `filter_text` (solo lectura) y `is_filtering`.

**Teclas en `on_key`:**
- Imprimible de un carácter, más el espacio si ya hay filtro: añade al texto y se detiene el evento.
- `Backspace` con filtro: borra el último carácter, o quita el filtro si se vacía.
- `Esc` con filtro: quita el filtro.

### D3. Pintar los resultados con la API de `Tree`
`_show_filter()` hace lo siguiente:

1. Calcula las coincidencias: entradas cuyo `name.lower()` contiene `texto.lower()`.
2. Vacía la raíz con `root.remove_children()`.
3. Para cada coincidencia, recorre sus partes relativas a la raíz y crea o reutiliza un nodo por ruta, con un mapa de ruta a nodo:
   - las carpetas con `allow_expand=True`, `data=DirEntry(path, loaded=True)` y desplegadas;
   - los ficheros con `allow_expand=False`.

   Al marcarlas como cargadas, `DirectoryTree` no lee el disco al desplegarlas.
4. La etiqueta es un `Text` con `stylize("bold yellow", i, j)` en cada aparición, sin distinguir mayúsculas.
5. El cursor va a la línea de la primera coincidencia y se ajusta `border_title`.

La clase `-filtering` muestra un borde superior (`border-top: solid $accent`) donde va el título.

Los hermanos se ordenan como en `DirectoryTree`: primero las carpetas y luego por nombre en minúsculas. Por eso primero se construye la estructura (un árbol de rutas en memoria) y después se insertan los nodos de cada nivel en ese orden.

### D4. Restaurar
`_clear_filter()` hace lo siguiente:

1. Guarda la ruta resaltada.
2. Reconstruye un esqueleto: vacía la raíz y, para cada carpeta de `_restore_open` ordenada por profundidad, crea su cadena de nodos desplegados.
3. Fija el cursor en la ruta resaltada si existe en el esqueleto.
4. Llama a `reload_node(self.root)`.

`_reload` reabre esas carpetas desde disco y recoloca el cursor en la ruta resaltada o en su ancestro visible más cercano. Por último quita la clase y el título.

### D5. `reload()` con filtro
`reload()` se sobrescribe:

- con filtro, vuelve a listar las entradas, repinta y devuelve `AwaitComplete` de una corrutina vacía;
- sin filtro, llama a `super().reload()`.

Así guardar un fichero nuevo o borrar no pierden el filtro.

## Risks / Trade-offs

- **Proyectos enormes.** El listado se hace una vez al empezar el filtro, en el hilo principal, con el límite de 20 000 entradas. Con proyectos normales tarda milisegundos. Si hiciera falta, se movería a un hilo.
- **El borde superior ocupa una fila** solo mientras se filtra.

## Migration Plan

No hace falta migrar nada.

## Open Questions

_Ninguna._
