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
Aceptada 2026-12-18. Cada dispositivo Edge tiene su propia clave; Platform guarda sólo el hash SHA-256 en una tabla `device_credentials` separada de `devices`, para que la lectura de dispositivos nunca exponga el hash. SHA-256 sin sal es suficiente porque las claves emitidas tienen 256 bits aleatorios y permite buscar por índice; un hash lento (Argon2) obligaría a recorrer credenciales. La clave determina organización, instalación y dispositivo: el cuerpo no puede elegirlos, y cualquier discrepancia responde 401 genérico. Emitir una clave nueva revoca las anteriores al instante (sin periodo de gracia). La credencial demo `visia-edge-demo-local` pertenece sólo a `edge-demo-01`, está marcada `is_demo` y se rechaza en producción.

## ADR-007 · Lote Edge con rechazos parciales (PLT-02)
Aceptada 2026-12-18. Una cámara desconocida invalida sólo su evento, que se informa en `rejected`; los eventos válidos del mismo lote se guardan. Errores de identidad (organización, instalación, dispositivo o credencial) siguen invalidando el lote completo. El cambio es aditivo para clientes que ignoran campos nuevos.

## Decisiones abiertas
- Almacenamiento de evidencias (S3 compatible frente a filesystem on-premise).
- Enrolamiento de dispositivos en terreno (entrega segura de la clave al equipo) y si la rotación necesita periodo de gracia con dos claves activas.
- Política de retención por organización y clasificación de datos.
- Método de RLS PostgreSQL adicional a los filtros de aplicación.

