# Changelog

## Sin publicar · 2026-12-18 · rama `edge-plt03-plt02`
- PLT-03: credencial por dispositivo Edge guardada como hash (migración `0002`), validación de organización/instalación/dispositivo contra la credencial con 401 genérico, y endpoints auditados `POST/GET/DELETE /api/v1/devices/{device_id}/credentials` (`devices.manage`). La clave demo queda como credencial de `edge-demo-01`, rechazada en producción.
- PLT-02: `events/batch` acepta los eventos válidos y devuelve `rejected` para cámaras desconocidas en lugar de descartar el lote.
- Simulador: `VISIA_DEVICE_KEY` y `VISIA_EDGE_URL` configurables.
- Rotación programada con gracia configurable (24 h) y máximo dos credenciales por dispositivo; revocación de emergencia e individual; `last_used_at` (migración `0003`).
- Cámaras validadas contra organización, instalación y dispositivo en eventos, evidencias (`evidence_camera_mismatch`) y heartbeat (`cameras_rejected`).
- Procedimiento `APROVISIONAMIENTO_EDGE.md`.

## 0.1.0 · 2026-12-17
- Núcleo full-stack multiempresa, autenticación y permisos.
- Dashboard, infraestructura, eventos, incidentes y notificaciones.
- Contrato de ingesta y simulador Edge inicial.
- Entorno local, pruebas y documentación compartida.

