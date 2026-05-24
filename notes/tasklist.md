 1. Guardar los ficheros nuevos en la ruta que queramos, no la raíz del directorio abierto. Sistema de autocompletado en función de la estructura de directorios del sistema.
 3. Implementar multiedición (2 o más pantallas de editor) mediante algún comando
 5. Grabación de voz para crear notas de voz y transcripcion mediante api key de llm
 6. ¿aviso errores ortográficos aunque sea en inglés? estaria bien en español también
 7. conexion mongo y sqlite. y soporte para queries y exploración de tablas / colecciones
 8. soporte para html y xml
 9. Abrir un directorio remoto conectándonos por sshs
 11. conectarnos a drive de forma sencilla
 12. añadir guardar como con control mayus s
 14. visualización del estado de git, el estilo en que se hace en otras aplicaciones, no hay que reinventar nada. es importante tanto poder ver qué ficheros están modificados, como, entrando en cada uno de ellos, ver claramente el diff. idealmente, estaría bien poder hacer commit, push, rollback, volver a commits anteriores, etc. todo esto con navegación de teclado.
 15. vamos a implementar un buscador en el explorador de archivos: al escribir, aparece automáticamente una barra de búsqueda con el texto que escribimos y se marcan en amarillo las coincidencias de directorios y ficheros. luego, podremos navegar únicamente entre los resultados del filtro. los ficheros deben mostrar los ancestros de directorios a los que pertenecen, para no perder la perspectiva. sería como actualizar el arbol de ficheros en tiempo real mientras escribimos. si pulsamos escape, se borra el filtrado, desaparece la barra de búsqueda, y el árbol de ficheros vuelve al estado original
 16. 
