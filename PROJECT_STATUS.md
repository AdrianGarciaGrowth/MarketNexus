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
