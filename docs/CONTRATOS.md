# Contratos Edge ↔ Platform

Estado: propuesta implementada parcialmente para simulación.

- `POST /api/v1/edge/events/batch`: ingesta idempotente; `event_id` es la clave externa.
- `POST /api/v1/edge/heartbeat`: conectividad, telemetría y estado de cámaras.
- `POST /api/v1/edge/configurations/{version}/ack`: reservado en backlog.

Los tipos `intrusion`, `dwell` y `line` conservan la semántica de Event v1. Platform añade metadatos administrativos sin mutar `original_payload`.

## Autenticación de dispositivo (PLT-03, 2026-12-18)

- Cada dispositivo envía su propia clave en `X-Device-Key`. Platform guarda sólo su hash SHA-256 (`device_credentials`); la clave en claro se muestra una única vez al emitirla.
- La clave identifica al dispositivo. `organization_ref` (slug), `site_ref` (código) y `device_ref` del heartbeat y de **cada** evento del lote deben ser los del dispositivo dueño de la clave. Si algo no coincide, o la clave no existe, está revocada o la organización está inactiva, la respuesta es `401 {"detail":"Credencial de dispositivo inválida"}` para el lote completo, sin distinguir la causa.
- Cambio respecto de 0.1.0: una organización, instalación o dispositivo desconocidos en el cuerpo ya no responden 404 sino 401 (con credencial válida, son referencias ajenas al dispositivo). Siguen siendo error del lote completo.
- Credencial de demostración: `edge-demo-01` tiene sembrada `visia-edge-demo-local` como credencial propia marcada `is_demo`. Sólo sirve para ese dispositivo y se rechaza con `VISIA_ENV=production`.
- Administración (sesión de usuario, `X-Organization-Id` y permiso `devices.manage`; el dispositivo debe pertenecer a la organización y a las instalaciones de la membresía, si no 404/403):
  - `POST /api/v1/devices/{device_id}/credentials`: emite una clave nueva (`vdk_…`, 256 bits) y revoca de inmediato las activas (rotación). Respuesta: `id`, `device_id`, `key_hint`, `is_demo`, `created_at`, `created_by`, `revoked_at`, `revoked_by`, `active` y `device_key` (única vez). Auditoría: `device.credential.issue` o `device.credential.rotate`.
  - `GET /api/v1/devices/{device_id}/credentials`: historial sin clave ni hash.
  - `DELETE /api/v1/devices/{device_id}/credentials`: revoca todas las activas; responde `revoked` y `revoked_credential_ids`. Auditoría: `device.credential.revoke`.

## Respuesta de `events/batch` (PLT-02, 2026-12-18)

```json
{"accepted":["e1"],"duplicates":["e0"],"rejected":[{"event_id":"e2","reason":"unknown_camera"}],"accepted_count":1}
```

- Cambio aditivo: `accepted`, `duplicates` y `accepted_count` conservan su significado; `rejected` es nuevo y siempre está presente (lista vacía si no hay rechazos).
- Un `camera_ref` que no existe en la organización del dispositivo ya no responde 404 ni descarta el lote: el evento va a `rejected` con `reason: "unknown_camera"` y no se guarda; los demás se procesan. Razones posibles hoy: `unknown_camera`.
- Un evento ya recibido se informa en `duplicates` antes de validar la cámara. Un evento rechazado puede reenviarse cuando la cámara se registre; hasta entonces se vuelve a rechazar.

Diferencias abiertas respecto de los esquemas originales: el esquema Edge original usa ID de cámara legible y timestamp entero; Platform normaliza referencias internas UUID, conserva el valor fuente, acepta ISO-8601 y guarda el payload original. Se requiere una suite de conformidad conjunta antes de cerrar v1.

