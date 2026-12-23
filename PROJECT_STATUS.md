# MarketNexus · 23 de diciembre de 2026

Base pública de main observada en GitHub, b8dfb8c8822d147130535a7aeb4548faf1ff6ecc. El HTML de /masterclass y event.js coinciden byte por byte con la copia descargada antes de editar. El backend desplegado no se ha identificado.

La API pública indica registro abierto y fecha pendiente. El enlace de WhatsApp apunta al número previsto. Las 13 pruebas de Python pasaron con datos locales.

## Cambio del formulario

El formulario mostraba un error genérico y permitía reintentos tras el cierre. Ahora bloquea el envío ante 409 y 503 y explica el límite de intentos ante 429. Se probaron los estados 409, 503, 429 y 500 con node tests/event-status.js. Verificar estos casos en navegador antes del despliegue.

## Próximos pasos

1. Confirmar fecha, zona horaria y enlace privado con el organizador.
2. Validar la vista móvil y de escritorio, el alta de prueba, la confirmación en un buzón autorizado, el reenvío y WhatsApp.
3. Revisar CRM, cola de envíos y copias de seguridad con acceso administrativo. No sustituir la base de producción.
4. Publicar los cambios revisados, recargar PythonAnywhere y comprobar la versión servida.

## 23 de diciembre · Masterclass y formulario

La fecha del evento se configuró en producción para el lunes 28 de diciembre de 2026 a las 20:00 en Bogotá. Los avisos quedaron en cola. Falta confirmar entrega y agregar el enlace privado de la sala.

Bolsa de Valores conserva la clave stocks y ahora aparece primero. Inversiones usa investments en el formulario, la validación y el CRM. La portada muestra una recreación del Charging Bull con tipografía HTML. Los botones responden al puntero y al toque, con indicador durante el registro y soporte para movimiento reducido.

Ejecutar python -m unittest discover -s tests y node tests/event-status.js. Recargar la aplicación WSGI al actualizar la lista de intereses.

## Portada integrada
El formulario original comparte la portada del toro. En escritorio ocupa el lado azul y en móvil se superpone al borde inferior de la fotografía. Se conservan las opciones y la lógica de inscripción. Pasaron las 14 pruebas de Python y las comprobaciones de estados en JavaScript.

## Horario y navegación móvil
Se destaca la masterclass gratuita y se muestra el horario de America/Bogota con bandera, independientemente de la zona del visitante. En móvil se elimina el fragmento #form al abrir y se evita restaurar el desplazamiento inicial. Los enlaces internos siguen funcionando. Pruebas locales con TZ=Asia/Tokyo y 14 pruebas de Python correctas.
