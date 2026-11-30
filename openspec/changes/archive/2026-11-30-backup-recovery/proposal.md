# Proposal

## Why

El análisis (`notes/analisis-2026-11-27.md` §10, punto 8) dejó fuera la copia de respaldo. Si el terminal se cierra, la app se cuelga o se apaga el equipo, hoy se pierde todo lo que no estaba guardado, incluidas las pestañas sin título. El autoguardado (`autosave`) es opcional, está desactivado por defecto y no cubre las pestañas sin título.

## What Changes

- **Copias de respaldo continuas.**
  - Cada 5 segundos, el texto de cada pestaña con cambios sin guardar, también las sin título, se copia en `.vg-notebook-backups/`, en la carpeta de trabajo junto a `config.json`.
  - Solo se escribe si el texto cambió desde la última copia.
  - La copia de una pestaña se borra cuando se guarda, se cierra o se descartan sus cambios.
  - Al salir de forma normal con `Ctrl+Q` se borran todas, así que solo quedan copias si la app terminó de forma anómala.
  - Los ficheros de solo lectura (PDF) no tienen copia.
- **Recuperación al arrancar.**
  - Si quedan copias de una ejecución que ya no está en marcha, la app pregunta: `Recover N unsaved document(s) from a session that did not end properly?`.
  - **Sí**: cada documento se abre con el texto recuperado como cambio sin guardar. Si el fichero ya está abierto, por ejemplo por la sesión, se usa su pestaña. Un fichero que ya no existe o una pestaña sin título se abren con su nombre, y al guardar se escriben en su ruta o se pide un nombre.
  - **No**: las copias se descartan.
- **Varias instancias**: cada copia guarda el PID de su proceso, y nunca se ofrecen las de una instancia que sigue en marcha.

### Decisiones tomadas sin preguntar

Por indicación del usuario, decidí yo:

- **Siempre activo y sin configuración**, cada 5 s: es una red de seguridad, no una preferencia.
- **Copias junto a `config.json`**, en la carpeta de trabajo, igual que el resto del estado de la app. Se añaden a `.gitignore`.
- **Recuperar como cambio sin guardar**: nunca se escribe el fichero original sin que el usuario guarde. En texto, deshacer vuelve a la versión del disco.

### Fuera de alcance

- Historial de versiones o copias de ficheros guardados.
- Configurar el intervalo o la carpeta.
- Recuperar la posición del cursor o el modo de vista.

## Capabilities

### New Capabilities

_Ninguna._

### Modified Capabilities

- `file-sync`: añade las copias de respaldo y la recuperación al arrancar.

## Impact

- **Código**:
  - módulo nuevo `managers/backup_manager.py`, sin Textual;
  - `app.py`: intervalo `backup_unsaved()`, limpieza al salir, flujo de recuperación y `_create_csv_editor(..., text=)`;
  - `.gitignore`.
- **Tests**: `tests/test_backups.py`.
