Vamos a hacer un refactor total de la vista de ficheros csv. Te voy a dar una serie de requisitos que la nueva implementación debe cumplir:

    1. El sitema permitirá alternar entre una vista tabular y la vista del texto plano (raw) del csv. El comando para alternar entre vistas será Ctrl + ,
    2.  Tanto en la vista tabular como de texto, cada columna se mostrará de un color, según el esquema de colores definidos para csv en el json de temas.
    3. Para delimitar las celdas, el sistema usará el caracter definido en la configuración global como separador csv.
    4. Cuando el usuario haga un cambio desde la vista de texto, el cambio se mantiene al cambiar a la vista tabular.
    5. En ambas vistas el usuario podrá editar el contenido de cualquier celda, incluidas las de la cabecera.


Comienza con la refactorización teniendo en cuenta estos requisitos