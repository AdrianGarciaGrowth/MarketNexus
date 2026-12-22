# Masterclass en vivo

La ruta /masterclass presenta la clase en español y permite apuntarse antes de fijar fecha. El título y el temario son propuestas editables en static/masterclass.html. La vista antigua en preview/ es solo una maqueta. Las campañas en español del panel apuntan a la clase. Inglés y portugués conservan la página educativa general.

## Operación

1. Desplegar la versión de main en un servidor Python con disco persistente y HTTPS según README. El repositorio público no debe almacenar registros, contraseñas ni enlaces de sala. GitHub Pages por sí solo no ejecuta el servidor.
2. Configurar el responsable de datos, el acceso administrativo, el envío SMTP y las opciones ENABLE_CAPTURE y ENABLE_EMAIL. Validar con una dirección propia antes de compartir. En WSGI programar el proceso de correo externo o ejecutarlo manualmente desde el panel. No ejecutar dos trabajadores simultáneamente.
3. Abrir /admin y seleccionar Masterclass. Sin fecha, la confirmación por correo registra al asistente en espera. Solo se programa correo del evento. El interés multinivel es opcional y no autoriza promoción.
4. Cuando la fecha esté acordada, guardar la hora de Bogotá y la URL HTTPS de la reunión en el panel. Se programa un aviso de acceso para cada persona confirmada y recordatorios a 24 horas y una hora cuando todavía correspondan. Cambiar fecha o sala vuelve a programar los avisos. La plataforma no crea la reunión. El enlace es compartido, por lo que se recomienda activar la sala de espera en la plataforma de video.
5. Revisar la cola de correo y su límite compartido de 50 envíos diarios. No se garantiza que los mensajes lleguen a tiempo si la cuota se agota o no hay proceso de envío. Revisar los envíos inciertos antes de reintentarlos. El sistema gestiona una sola edición de la clase.
6. El registro se cierra al inicio. Para ensayar, usar datos ficticios y ejecutar python -m unittest discover -s tests. Las pruebas simulan SMTP y no envían mensajes.

## Propuesta de clase de 45 minutos

- 5 minutos para presentar el objetivo y revelar las afiliaciones comerciales.
- 10 minutos para comparar acciones, divisas y opciones.
- 10 minutos para ilustrar una variación de precio en una simulación.
- 10 minutos para revisar costos, pérdidas y limitaciones de una estrategia automatizada.
- 10 minutos de preguntas. Evitar promesas de resultados y recomendaciones personalizadas.
