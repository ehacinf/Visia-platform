# Contratos Edge ↔ Platform

Estado: propuesta implementada; PLT-02/PLT-03 en la rama `edge-plt03-plt02`, pendiente de validación conjunta con VIS IA Edge antes de fusionar. Procedimiento de credenciales: `APROVISIONAMIENTO_EDGE.md`.

- `POST /api/v1/edge/events/batch`: ingesta idempotente; `event_id` es la clave externa.
- `POST /api/v1/edge/heartbeat`: conectividad, telemetría y estado de cámaras.
- `POST /api/v1/edge/configurations/{version}/ack`: reservado en backlog.

Los tipos `intrusion`, `dwell` y `line` conservan la semántica de Event v1. Platform añade metadatos administrativos sin mutar `original_payload`.

## Autenticación de dispositivo (PLT-03, 2026-12-18)

- Cada dispositivo envía su propia clave en `X-Device-Key`. Platform guarda sólo su hash SHA-256 (`device_credentials`); la clave en claro se muestra una única vez al emitirla. Las claves emitidas son `vdk_` + 32 bytes de `secrets.token_urlsafe` (aleatoriedad criptográfica, 256 bits).
- La clave identifica al dispositivo. `organization_ref` (slug), `site_ref` (código) y `device_ref` del heartbeat y de **cada** evento del lote deben ser los del dispositivo dueño de la clave. Si algo no coincide, o la clave no existe, está revocada o vencida, o la organización está inactiva, la respuesta es `401 {"detail":"Credencial de dispositivo inválida"}` para el lote completo, sin distinguir la causa.
- Cambio respecto de 0.1.0: una organización, instalación o dispositivo desconocidos en el cuerpo ya no responden 404 sino 401 (con credencial válida, son referencias ajenas al dispositivo). Siguen siendo error del lote completo. Comportamiento esperado de Edge, a confirmar en la validación conjunta: tratar 401 como fallo de credencial o de configuración, sin descartar los eventos ni reintentar en bucle cerrado, y conservarlos en su cola local hasta corregir la clave o las referencias.
- Credencial de demostración: `edge-demo-01` tiene sembrada `visia-edge-demo-local` como credencial propia marcada `is_demo`. Sólo sirve para ese dispositivo y se rechaza con `VISIA_ENV=production`.

### Ciclo de vida de la credencial

| Estado | Autentica | Significado |
|---|---|---|
| `active` | sí | Credencial vigente, sin vencimiento. |
| `grace` | sí | Credencial anterior tras una rotación programada; vence en `expires_at`. |
| `expired` | no | Venció el periodo de gracia. |
| `revoked` | no | Revocada por rotación con más de dos claves, por emergencia o individualmente. |

- Rotación programada: emitir una clave nueva deja en `grace` la credencial utilizable usada más recientemente (o, si ninguna se usó, la más nueva) durante `VISIA_DEVICE_CREDENTIAL_GRACE_HOURS` (24 h por defecto, 0–168; 0 = revocación inmediata). Cualquier otra credencial utilizable se revoca en el acto: **nunca hay más de dos credenciales utilizables por dispositivo**. Rotar de nuevo no extiende la gracia ya concedida.
- Revocación de emergencia: inmediata y total, incluidas las credenciales en gracia.
- `last_used_at` registra la última petición Edge **exitosa** con esa credencial; permite comprobar que el equipo ya usa la clave nueva antes de cerrar la gracia.

### Endpoints de administración

Requieren sesión de usuario, `X-Organization-Id` y permiso `devices.manage`. El dispositivo debe pertenecer a la organización (si no, 404) y a las instalaciones de la membresía (si no, 403). Ninguna respuesta incluye el hash; sólo la emisión incluye la clave.

- `POST /api/v1/devices/{device_id}/credentials`: emisión o rotación programada. Respuesta: `id`, `device_id`, `key_hint`, `is_demo`, `state`, `active`, `created_at`, `created_by`, `expires_at`, `last_used_at`, `revoked_at`, `revoked_by`, `device_key` (única vez), `grace_credential_id` y `grace_expires_at`. Cabeceras `Cache-Control: no-store` y `Pragma: no-cache`. Auditoría: `device.credential.issue` (primera) o `device.credential.rotate`, con usuario, `credential_id`, `key_hint`, `grace_hours`, `grace_credential_id`, `grace_expires_at` y `revoked_credential_ids`.
- `GET /api/v1/devices/{device_id}/credentials`: historial con estado, sin clave ni hash.
- `DELETE /api/v1/devices/{device_id}/credentials`: revocación de emergencia de todas las credenciales no revocadas. Responde `revoked` y `revoked_credential_ids`. Auditoría: `device.credential.revoke` con `scope: "all"`.
- `DELETE /api/v1/devices/{device_id}/credentials/{credential_id}`: revoca sólo esa credencial (cierra la gracia antes de tiempo); 404 si no existe en ese dispositivo o ya estaba revocada. Auditoría: `device.credential.revoke` con `scope: "single"`.

## Pertenencia de cámaras (2026-12-18)

Una cámara sólo es válida para un mensaje Edge si su registro en Platform pertenece a la **organización, instalación y dispositivo autenticados**. Una cámara de otro dispositivo de la misma instalación, de otra instalación o de otra organización se trata igual que una inexistente.

- Eventos: el evento se rechaza (`unknown_camera`) y no se guarda; tampoco su evidencia ni su incidente.
- Evidencias: heredan la cámara del evento. Si `evidence.camera_ref` viene y es distinto del `camera_ref` del evento, el evento se rechaza con `evidence_camera_mismatch`.
- Telemetría (`heartbeat`): sólo se actualiza el estado de las cámaras del dispositivo. La respuesta añade `cameras_rejected: [camera_ref]` (cambio aditivo) con las ignoradas; la telemetría del propio dispositivo se guarda igualmente.

```json
{"status":"accepted","cameras_updated":["camera-01"],"cameras_rejected":["camera-09"]}
```

## Respuesta de `events/batch` (PLT-02, 2026-12-18)

```json
{"accepted":["e1"],"duplicates":["e0"],"rejected":[{"event_id":"e2","reason":"unknown_camera"}],"accepted_count":1}
```

- Cambio aditivo: `accepted`, `duplicates` y `accepted_count` conservan su significado; `rejected` es nuevo y siempre está presente (lista vacía si no hay rechazos).
- Una cámara no autorizada ya no responde 404 ni descarta el lote: el evento va a `rejected` y los demás se procesan.
- Razones posibles: `unknown_camera` (cámara inexistente o no asignada al dispositivo e instalación autenticados) y `evidence_camera_mismatch`.
- Un evento ya recibido se informa en `duplicates` antes de validar la cámara. Un evento rechazado puede reenviarse cuando la cámara quede registrada para ese dispositivo; hasta entonces se vuelve a rechazar.
- Errores de lote completo: 401 (credencial o identidad), 422 (cuerpo inválido; máximo 200 eventos).
