# HIPER HOUSE — Sistema de órdenes de compra (versión 0.1)

Aplicación independiente de la biblioteca de fichas. No necesita modificar el repositorio del generador. Prototipo funcional con lógica probada localmente, aún sin publicar ni conectar servicios reales.

## Arranque de demostración local

1. Python 3.11/3.12. `python -m pip install -r requirements.txt`.
2. Windows PowerShell: `$env:HH_DEMO="1"`; macOS/Linux: `export HH_DEMO=1`.
3. `python -m streamlit run app.py`. Acceso admin de demostración: usuario `demo`, contraseña `demo`. Solo datos ficticios; no usar este modo en producción.
4. `python -m pip install pytest` y `python -m pytest -q` ejecuta pruebas del motor (SQLite temporal).

## Publicación en Streamlit

- Crear repositorio **privado** nuevo `hiper-house-compras` (no reutilizar el anterior), subir estos archivos incluidos los ocultos `.streamlit/config.toml` y `.gitignore`. No subir `secrets.toml`.
- Crear proyecto PostgreSQL independiente (por ejemplo Supabase); obtener URL de conexión persistente. Usar conexión con SSL y un usuario de aplicación de privilegios mínimos. La aplicación crea sus tablas automáticamente en una base vacía. No usar la base de datos de otra app.
- Generar contraseña de administración en el equipo propio ejecutando `python password.py`. No compartir la contraseña en el chat ni en GitHub.
- En Streamlit Community Cloud seleccionar el repositorio, rama principal y `app.py`. En Advanced settings → Secrets copiar los campos del ejemplo `.streamlit/secrets.example.toml`, con valores propios. Configurar `public_url` con la URL real. No activar `HH_DEMO`.
- Ingresar al panel, cargar el logo ORIGINAL y QR bancario de monto abierto. No se aceptan solicitudes reales hasta que estén configurados el logo, el QR y URL pública.
- Cargar productos: Excel (plantilla descargable), formulario privado o ZIP de la biblioteca actual. En los ZIP se importan código, nombre, modelo, precios, primera línea de características y foto. Se solicita categoría porque el archivo original no la contiene. Revisar precios importados y estado disponible antes de publicar. No se altera el ZIP original.
- Comprobar con datos de prueba en entorno separado antes de compartir el enlace con clientes. El primer correlativo de una base vacía es 1000; no borrar pedidos reales para reiniciar.

## Reglas de negocio

- Fecha y hora Bolivia; formato OC-MMDDYY-correlativo, correlativo global sin reinicio; generación transaccional.
- Validez inicial dos horas; se conserva al editar. El vencimiento se calcula al consultar o realizar operaciones, sin proceso programado. El administrador puede reactivar y ampliar. Una orden con comprobante recibido pero no confirmado también vence al cumplirse el plazo; reactivar para continuar la verificación si corresponde.
- Precio de oferta único válido; precio normal publicitario. No hay inventario automático. AGOTADO bloquea nuevas compras y aumentos del producto. La edición mantiene precios de líneas existentes, las nuevas usan el precio actual. El stock no está reservado.
- El cliente accede por enlace secreto aleatorio de alta entropía. La base guarda el hash del token; no usar el número correlativo como contraseña. No compartir enlaces con terceros. Los documentos se generan de la versión vigente y están protegidos por el acceso a la orden.
- Edición del cliente solo mientras pendiente, vigente y sin comprobante. El administrador puede modificar pendientes, vencidas y pagadas no enviadas; si existe diferencia de pago deberá conciliarla manualmente antes de marcar envío. Anulación no borra el registro; si hay pago, registrar devolución/gestión en motivo.
- El comprobante es evidencia suministrada por cliente, no confirmación bancaria. El administrador debe validar monto y operación en el banco. No se ejecutan pagos ni devoluciones automáticos.
- Los documentos PDF/PNG provienen de un mismo PDF. El QR se imprime solo si el pedido permite pago. Pie de 3 renglones solicitado; fecha de vencimiento vigente se muestra incluso tras una ampliación.
- Registro de auditoría de eventos (instantáneas sin token ni binarios). Exportación XLSX con una fila por producto de cada orden; los importes totales se repiten en filas de la misma orden, por tanto no sumarlos directamente.

## Integraciones opcionales

Google Drive: habilitar API y OAuth con permisos para una carpeta **privada y nueva** para pedidos; añadir sección `[drive]`. Los respaldos se intentan después de cada cambio, guardando ZIP de PDF/PNG/JSON y comprobante. Se mantiene la orden en PostgreSQL aunque falle la integración. Reintento manual desde el panel. No usar la carpeta de fichas. Un token OAuth en modo de pruebas puede caducar. Configurar respaldo regular de PostgreSQL aparte.

Correo: configurar servidor SMTP SSL, cuenta de envío, credencial de aplicación y correo administrativo. WhatsApp: configurar API oficial de Meta y plantilla aprobada de tres variables de texto (evento, orden, estado), destinatario administrativo. Las notificaciones se intentan al guardar y pueden fallar; no son una garantía de entrega. No se han probado con cuentas reales. No enviar datos personales en mensajes. Los clientes consultan con enlace privado; notificación automática al cliente aún no incluida.

## Pendientes antes de producción

- Prueba de interfaz Streamlit completa y persistencia/concurrencia en PostgreSQL real; el entorno de desarrollo usado solo probó lógica local y documentos.
- Verificar logo, QR, diseño móvil, tiempos y condiciones comerciales con los archivos reales.
- Validación de configuración de Drive y notificaciones con cuentas reales. Automatización de reintentos/cola de notificaciones y política de retención y copias de seguridad.
- Endurecer autenticación de administración antes de tráfico público: acceso OIDC/identidad administrada con MFA y protección de intentos global, auditoría de accesos, límites de solicitudes y controles contra abuso. Inicio de sesión actual con PBKDF2, bloqueo por sesión y caducidad por inactividad; no sustituye a un proveedor de identidad. Solo una cuenta por ahora. Roles y cuentas de vendedores se deberán añadir después; no están implementados aún.
- Revisar tratamiento de datos personales, acceso mínimo, retención, privacidad, y seguridad de comprobantes (validación antivirus y límites). No introducir datos reales en demostración.
- Importación directa desde la biblioteca Drive programada en modo lectura; requiere configurar `[catalog_drive]` con credenciales OAuth que ya tengan acceso a esa carpeta, probar conexión y elegir categoría por lote. También admite múltiples ZIP locales. Evitar importar secretos o fichas de otras empresas.
