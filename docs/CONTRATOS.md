# Contratos Edge ↔ Platform

Estado: propuesta implementada parcialmente para simulación.

- `POST /api/v1/edge/events/batch`: ingesta idempotente; `event_id` es la clave externa.
- `POST /api/v1/edge/heartbeat`: conectividad, telemetría y estado de cámaras.
- `POST /api/v1/edge/configurations/{version}/ack`: reservado en backlog.

Los tipos `intrusion`, `dwell` y `line` conservan la semántica de Event v1. Platform añade metadatos administrativos sin mutar `original_payload`. Las credenciales demo de dispositivos no son adecuadas para producción.

Diferencias abiertas respecto de los esquemas originales: el esquema Edge original usa ID de cámara legible y timestamp entero; Platform normaliza referencias internas UUID, conserva el valor fuente, acepta ISO-8601 y guarda el payload original. Se requiere una suite de conformidad conjunta antes de cerrar v1.

