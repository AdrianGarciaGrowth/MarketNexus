# MarketNexus

Plataforma de adquisición orgánica educativa y CRM privado, independiente de marcas de terceros. Español, English, Português.

## Qué incluye

- Landing adaptable a móvil, selector de idioma y países, guía y diario descargables, calculadora de exposición hipotética.
- Registro con autorización explícita, mayoría de edad, intereses, origen UTM y clasificación por interés declarado. No solicita capital ni ingresos.
- CRM autenticado con estados, notas, filtros, estadísticas, exportación CSV y eliminación.
- Radar de enlaces de búsqueda pública por tema, región e idioma; no extrae contactos ni publica.
- Generador de borradores basado en plantillas (sin API de IA), calendario y enlaces de campañas.
- Secuencia educativa de email con doble consentimiento, baja, límite diario, cola y control de fallos. **Requiere SMTP externo**.
- SQLite persistente, pruebas automáticas en GitHub Actions, Docker y adaptador WSGI.

**Estado inicial seguro:** registro y correos desactivados. No hay base de prospectos en GitHub; el CRM está vacío. No existe integración con servicios de trading, pagos, ejecución de operaciones, reclutamiento MLM o señales. Tampoco se automatizan DMs, scraping ni publicación en redes.

## 1. Inicio local sin dependencias

Instala Python 3.12 o superior. Clona el repositorio y entra al directorio.

```sh
git clone https://github.com/AdrianGarciaGrowth/MarketNexus.git
cd MarketNexus
```

En PowerShell:

```powershell
$env:ADMIN_PASSWORD = Read-Host "Contraseña privada de al menos 16 caracteres" -MaskInput
python app.py
```

En macOS/Linux:

```sh
read -rs -p "Contraseña privada de al menos 16 caracteres: " ADMIN_PASSWORD
export ADMIN_PASSWORD
python3 app.py
```

Abre http://localhost:8080/ (landing) y http://localhost:8080/admin (CRM).
La contraseña se establece en el entorno, **no en GitHub**. No uses una contraseña de ejemplo o reutilizada.

Para una prueba local, añade antes de lanzar:
```powershell
$env:CONTROLLER_NAME = "Nombre del responsable de prueba"
$env:ENABLE_CAPTURE = "true"
```
Usa solo correos ficticios para pruebas. La landing avisa cuando el registro está desactivado. Para reiniciar el servidor, Ctrl+C.

## 2. Publicación

GitHub Pages no ejecuta Python ni almacena registros; no publiques el panel como un sitio estático. El servidor requiere un proceso de Python, HTTPS, disco persistente y variables de entorno. Puede alojarse en una máquina propia con proxy HTTPS o en un proveedor compatible. No todos los planes gratuitos ofrecen almacenamiento persistente o correo saliente.

### Docker (servidor propio)

Copia .env.example a un archivo privado .env y completa valores. Genera una contraseña larga nueva. Asegura BASE_URL con el dominio exacto HTTPS (sin ruta). No actives captación hasta completar los requisitos del apartado 4.

```sh
docker build -t marketnexus .
docker volume create marketnexus-data
docker run -d --name marketnexus --restart unless-stopped --env-file .env -p 127.0.0.1:8080:8080 -v marketnexus-data:/data marketnexus
```

Configura un proxy inverso HTTPS (p. ej. Caddy/Nginx) hacia 127.0.0.1:8080. El puerto interno no debe ser público. Instancia única (sesiones en memoria). Antes de mover o actualizar, respalda con la API de respaldo SQLite y verifica la restauración. Conserva copias cifradas fuera del repositorio.

### Alojamiento WSGI (opcional)

En un proveedor WSGI con almacenamiento persistente, crea una aplicación Python 3.12 e importa `wsgi.application`. Define las variables de entorno **antes** de importar; por ejemplo, en un archivo privado fuera del repositorio, que no se publica. Usa una sola instancia/un worker; la sesión se pierde al reiniciar. Algunos proveedores gratuitos limitan los accesos de red y los trabajos programados. No presupongas SMTP disponible; si no existe, deja correo desactivado. En WSGI no se inicia el trabajador de fondo. Usa una tarea externa autorizada que ejecute `python app.py --send-due` con las mismas variables cuando el proveedor lo permita, o procesa manualmente desde el CRM; la purga también se ejecuta desde el CRM al procesar correos. No se ha probado contra un proveedor externo.

## 3. Correo educativo opcional

Configura SMTP_HOST, SMTP_PORT (587 con STARTTLS), SMTP_USER y SMTP_PASSWORD en el entorno privado. Configura el remitente según el proveedor y HTTPS real. Activa ENABLE_EMAIL=true **solo después** de verificar dominio/remitente, consentimiento, política antispam, costos y cuotas. El límite incorporado es 50 entregas diarias, o menos si el proveedor lo exige (ajusta el parámetro de send_due). En modo servidor, una tarea interna revisa la cola cada 10 min. Los mensajes de confirmación no activan la secuencia hasta que el visitante confirma por POST. Una baja cancela pendientes. Un intento incierto queda en estado sending para revisión, no se reenvía automáticamente. Revisa los rebotes y el estado de entrega con tu proveedor. Deshabilitar el correo impide nuevas suscripciones educativas desde la interfaz.

## 4. Lista previa a captar datos reales

- Identificar y verificar al responsable legal, correo de privacidad y jurisdicciones.
- Revisar aviso de privacidad, consentimiento, plazos de retención, derechos y obligaciones internacionales. Configurar CONTROLLER_NAME y PRIVACY_EMAIL.
- Verificar el nombre MarketNexus y dominio/marca antes de publicar.
- Definir HTTPS, persistencia, copias de seguridad, acceso administrativo y medidas de seguridad/abuso apropiadas para producción.
- Usar una única instancia y contraseña única; el rate limit integrado es básico y se beneficia de protección adicional en el proxy/host.
- Probar registro real con un correo propio, confirmación, baja y eliminación. Confirmar disponibilidad/costos de SMTP y hosting.
- Activar ENABLE_CAPTURE=true tras completar los pasos. Mantener datos privados; no subir CSV, DB, secretos o respaldos.
- No utilizar la plataforma para promover servicios regulados ni membresías multinivel no verificadas. Cualquier futura oferta debe identificar la compañía, afiliación, precio, costos, riesgos, términos, compensación y estar permitida en cada país.
- En Colombia: Ley 1700/2013 artículo 11; Superfinanciera y Supersociedades advierten sobre restricciones relacionadas con forex/servicios financieros y multinivel. Revisar asesoría jurídica antes de cualquier comercialización.

## 5. Operación diaria

Consulta [PLAN-DE-CAPTACION.md](PLAN-DE-CAPTACION.md). Usa el radar para descubrir temas, el generador para crear borradores, el calendario para planificar, y los enlaces UTM para medir fuentes. El sistema automatiza la gestión de registros, no genera tráfico de forma autónoma.

## 6. Pruebas

```sh
python -m unittest discover -s tests -v
node --check static/public.js
node --check static/admin.js
node --check static/preferences.js
```

Pruebas locales abarcan registro, deduplicación, autenticación, origen de solicitud, exportación, etapas, persistencia, doble confirmación, cancelación, calendario, retención. No sustituyen una auditoría de seguridad ni un ensayo real de SMTP y hosting.

## Referencias operativas

- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site
- PythonAnywhere planes gratuitos: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- Ley 1700 de 2013: https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=56283
- Superintendencia Financiera: https://www.superfinanciera.gov.co/publicaciones/10115325/de-que-se-trata-el-mercado-forex/

No hay licenciamiento de terceros declarado para el código original. La publicación en GitHub no concede automáticamente autorización para reutilizarlo.
