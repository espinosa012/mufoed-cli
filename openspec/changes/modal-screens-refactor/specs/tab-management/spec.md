# Spec Delta

## MODIFIED Requirements

### Requirement: Indicador de cambios sin guardar
La etiqueta de la pestaña SHALL terminar en `*` mientras el contenido difiera del último estado guardado, y SHALL perder el `*` cuando vuelva a coincidir o se guarde. Esto aplica también a las pestañas sin título: una pestaña `untitled-N` con contenido se muestra como `untitled-N*`.

#### Scenario: Editar y deshacer
- **WHEN** el usuario escribe un carácter en `a.md` y después lo borra
- **THEN** la etiqueta pasa a `a.md*` y luego vuelve a `a.md`

#### Scenario: Guardar
- **WHEN** el usuario pulsa `Ctrl+S` en una pestaña `a.md*`
- **THEN** el fichero se escribe en disco, la etiqueta vuelve a `a.md` y se muestra la notificación "Saved a.md"

#### Scenario: Pestaña sin título
- **WHEN** el usuario pulsa `Ctrl+N`, escribe `hola` y después lo borra todo
- **THEN** la etiqueta pasa de `untitled-1` a `untitled-1*` y vuelve a `untitled-1`

## ADDED Requirements

### Requirement: Petición de nombre modal
La petición de nombre de fichero SHALL ser un diálogo modal: mientras está abierta, el foco MUST permanecer en ella y los atajos de la aplicación (`Ctrl+S`, `Ctrl+W`, `Ctrl+N`…) MUST NOT actuar. `Enter` SHALL aceptar el nombre y `Esc` SHALL cancelar. Nunca SHALL haber más de una petición de nombre abierta a la vez.

#### Scenario: Atajos bloqueados
- **WHEN** la petición de nombre está abierta y el usuario pulsa `Ctrl+N`
- **THEN** no se crea ninguna pestaña nueva y la petición sigue abierta con el foco

#### Scenario: Doble Ctrl+S
- **WHEN** el usuario pulsa `Ctrl+S` dos veces seguidas en una pestaña sin título
- **THEN** hay exactamente una petición de nombre abierta

### Requirement: Autocompletado de rutas al guardar
En la petición de nombre, `Tab` SHALL completar el último tramo de la ruta con el siguiente directorio cuyo nombre empiece por lo escrito, terminando en `/`:
- Las rutas relativas se resuelven desde la raíz del explorador; también se aceptan rutas absolutas y rutas que empiezan por `~`.
- Pulsar `Tab` de nuevo SHALL pasar a la siguiente coincidencia, volviendo a la primera tras la última.
- Escribir cualquier carácter SHALL reiniciar el recorrido.

#### Scenario: Directorio relativo a la raíz
- **WHEN** la raíz del explorador contiene el directorio `notas/`, la app se lanzó desde otro directorio y el usuario escribe `no` y pulsa `Tab`
- **THEN** el campo pasa a `notas/`

#### Scenario: Varias coincidencias
- **WHEN** la raíz contiene `docs/` y `drafts/`, el campo está vacío y el usuario pulsa `Tab` tres veces
- **THEN** el campo muestra sucesivamente `docs/`, `drafts/` y `docs/`

#### Scenario: Ruta absoluta
- **WHEN** el usuario escribe la ruta absoluta de un directorio seguida de `/` y el prefijo de un subdirectorio, y pulsa `Tab`
- **THEN** el último tramo se completa con ese subdirectorio

### Requirement: Guardar como
El sistema SHALL permitir guardar la pestaña actual con otro nombre o ruta, tenga o no ruta ya. Se accede con `Ctrl+Shift+S` en los terminales que distinguen esa combinación de `Ctrl+S`, y SHALL estar siempre disponible como comando "save as" de la paleta (`Ctrl+P`). La petición de nombre SHALL rellenarse con la ruta actual (relativa a la raíz si está dentro de ella). Tras guardar, la pestaña SHALL apuntar al fichero nuevo y el original MUST NOT modificarse.

#### Scenario: Guardar una copia con otro nombre
- **WHEN** `notas.md*` está abierto con cambios y el usuario elige "save as" en la paleta y escribe `copia`
- **THEN** se crea `copia.md` con el contenido actual, la pestaña pasa a llamarse `copia.md` y `notas.md` conserva su contenido anterior

#### Scenario: Petición rellenada
- **WHEN** el usuario elige "save as" sobre `docs/notas.md`, que está dentro de la raíz del explorador
- **THEN** la petición de nombre muestra `docs/notas.md`

#### Scenario: Reabrir el original
- **WHEN** tras guardar `notas.md` como `copia.md` el usuario abre `notas.md` desde el explorador
- **THEN** se abre una pestaña nueva `notas.md`, distinta de `copia.md`

#### Scenario: Mismo nombre
- **WHEN** el usuario elige "save as" sobre `notas.md` y acepta la ruta propuesta sin cambiarla
- **THEN** el fichero se guarda en su sitio sin pedir confirmación de sobrescritura

### Requirement: Reglas de destino al guardar como
"Guardar como" SHALL aplicar las reglas de "Guardar un fichero sin título":
- se añade `.md` si no hay extensión;
- se pide confirmación si el destino existe y es otro fichero;
- no se guarda si el destino está abierto en otra pestaña.

Las pestañas de solo lectura SHALL avisar de que son de solo lectura, igual que con `Ctrl+S`.

#### Scenario: Destino existente
- **WHEN** el usuario elige "save as" sobre `notas.md`, escribe `otro` (con `otro.md` existente y sin abrir) y elige "No" al preguntar si sobrescribir
- **THEN** `otro.md` no cambia y la pestaña sigue siendo `notas.md`

#### Scenario: Solo lectura
- **WHEN** el usuario elige "save as" sobre la pestaña de un PDF
- **THEN** se muestra el aviso "This file is read-only" y no se pide nombre
