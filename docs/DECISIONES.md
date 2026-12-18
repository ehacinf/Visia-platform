# Registro de decisiones

## ADR-001 · Monolito modular
Aceptada. Reduce complejidad operativa; los límites de módulos quedan explícitos para una separación futura sólo si hay evidencia de necesidad.

## ADR-002 · Aislamiento multiempresa
Aceptada. Autorización por membresía en backend y filtro obligatorio por organización. Ningún identificador entregado por el cliente concede acceso por sí solo.

## ADR-003 · PostgreSQL con fallback SQLite local
Aceptada para P0. PostgreSQL es la base objetivo y Compose reproducible. Debido a que el Mac actual no tiene Docker, SQLite permite ejecutar y probar el recorrido sin instalación global.

## ADR-004 · Sesiones JWT firmadas
Aceptada para P0 local. Token corto, contraseña Argon2 y auditoría. Antes de producción: rotación de claves, refresh tokens revocables y almacenamiento del token en cookie HttpOnly.

## ADR-005 · Contrato Edge sigue propuesto
Aceptada. Se preservan `event_id`, tipos `intrusion`, `dwell` y `line`; endpoints de ingesta implementados requieren pruebas físicas antes de declararse integración real.

## ADR-006 · Credencial por dispositivo (PLT-03)
Aceptada 2026-12-18. Cada dispositivo Edge tiene su propia clave; Platform guarda sólo el hash SHA-256 en una tabla `device_credentials` separada de `devices`, para que la lectura de dispositivos nunca exponga el hash. SHA-256 sin sal es suficiente porque las claves emitidas tienen 256 bits aleatorios y permite buscar por índice; un hash lento (Argon2) obligaría a recorrer credenciales. La clave determina organización, instalación y dispositivo: el cuerpo no puede elegirlos, y cualquier discrepancia responde 401 genérico. Las claves se generan con `secrets.token_urlsafe(32)`. La credencial demo `visia-edge-demo-local` pertenece sólo a `edge-demo-01`, está marcada `is_demo` y se rechaza en producción.

**Rotación (actualizada 2026-12-18 por instrucción del responsable):** la rotación programada deja la credencial anterior en periodo de gracia configurable (`VISIA_DEVICE_CREDENTIAL_GRACE_HOURS`, 24 h por defecto, 0–168), con un máximo de dos credenciales utilizables por dispositivo; en gracia se conserva la usada por última vez para que una emisión perdida no deje al equipo sin acceso. La revocación de emergencia sigue siendo inmediata y total, y existe revocación individual para cerrar la gracia. Se registra `last_used_at` sólo en peticiones exitosas. El máximo de dos se garantiza en la aplicación con bloqueo de la fila del dispositivo (`SELECT … FOR UPDATE` en PostgreSQL; SQLite serializa escrituras).

## ADR-007 · Lote Edge con rechazos parciales (PLT-02)
Aceptada 2026-12-18. Una cámara desconocida invalida sólo su evento, que se informa en `rejected`; los eventos válidos del mismo lote se guardan. Errores de identidad (organización, instalación, dispositivo o credencial) siguen invalidando el lote completo. El cambio es aditivo para clientes que ignoran campos nuevos.

## ADR-008 · Pertenencia de cámaras al dispositivo autenticado
Aceptada 2026-12-18. Una cámara sólo es válida si pertenece a la organización, instalación y dispositivo de la credencial. Las cámaras ajenas se tratan como inexistentes (`unknown_camera`), sin revelar si existen en otro dispositivo. La evidencia hereda la cámara del evento y no puede declarar otra (`evidence_camera_mismatch`). El heartbeat ignora cámaras ajenas y las informa en `cameras_rejected`.

## Decisiones abiertas
- Almacenamiento de evidencias (S3 compatible frente a filesystem on-premise).
- Enrolamiento automatizado de dispositivos (hoy manual, según `APROVISIONAMIENTO_EDGE.md`) y frecuencia obligatoria de rotación.
- Política de retención por organización y clasificación de datos.
- Método de RLS PostgreSQL adicional a los filtros de aplicación.

