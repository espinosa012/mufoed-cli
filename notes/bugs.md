# Bugs detectados

    - La línea siguiente al final de una lista se muestra del mismo color que la lista, en vez de tomar el formato correspondiente en función de su etiqueta. Al hacer salto de línea, toma el formato correctto.

    - Por alguna razón, las listas se ven diferente si las ponemos al principio del archivo (si es lo primero que ponemos) que si las ponemos al final.
    - si hacemos control + q cuando está visible el modal para guardar un fichero, no se cierra la app. ¿debería?
    - Abrims un fichero, hacemos control + w y se muestra el modal preguntando si queremos guardar. pulsamos escape y desaparece el modal. los cambios no se han guardado. hacemos otra vez control + w y el fichero se cierra directamente, sin preguntar si queremos guardar y sin guardar los cambios, que se pierden.
    - al pulsar escape con el foco en el editor, se va el foco al editor. no debería ser así.
    - cuando tenemos texto seleccionado, si pulsamos escape, debería quitarse la selección. ahora mismo se va el foco al explorador. solucionar después del anterior.
    - duversos bugs en el autocompletado de guardar fichero
    - en un markdown (quizás también en otros), al ppulsar re o av page con mayus pulsado, no funciona. debería seleccionar el texto y funcionar el re/av
    - el delimitador de csv no se actualiza correctamente hasta reiniciar la aplicacion. Si tenemos asignado en settings como separador el caracter ',' y lo cambiamos a ';', la vista tabular no se corrige hasta que reiniciamos.
    - El autocierre de caracteres cuando el de apertura y cierre son iguales (comillas, comillas dobles), no funciona bien. Si por lo que sea, borramos el de cierre y luego lo cerramos manualmente, lo interpreta como de apertura, y escribe 2 en lugar de solo el de cierre.
    - De repente, parece que no se ponen las tildes (no lo entiendo, en este mismo fichero tenemos tildes, habremos roto algo...)