# Backlog

## P0 pendiente o parcial
- Flujo de invitación por correo: creación local implementada; proveedor externo pendiente.
- Recuperación de contraseña: endpoint local/auditable; UI dedicada pendiente.
- Configuraciones versionadas: modelo y estado en dispositivo; editor/difusión completa pendiente.
- Evidencias: metadatos y estados implementados; subida binaria y clips pendientes.
- Historial de salud: último estado implementado; series temporales completas pendientes.
- Paginación avanzada y exportación de reportes.
- Playwright contra PostgreSQL en CI.
- Rate limiting distribuido, refresh tokens, revocación y RLS antes de producción.
- Credenciales de dispositivo: UI en Infraestructura para emitir/rotar/revocar (hoy sólo API), registro de último uso y periodo de gracia opcional en rotación.
- Ingesta: validar que la cámara pertenezca a la instalación y al dispositivo del lote (hoy se busca por organización).

## Escenarios del simulador posteriores
Detección de persona/vehículo, evidencia expirada, reinicio, sincronización masiva, reloj desviado y versiones incompatibles. (La credencial revocada se cubre en pruebas de API; el simulador acepta `VISIA_DEVICE_KEY`.)

