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

## Decisiones abiertas
- Almacenamiento de evidencias (S3 compatible frente a filesystem on-premise).
- Flujo definitivo de enrolamiento y rotación de credenciales de dispositivo.
- Política de retención por organización y clasificación de datos.
- Método de RLS PostgreSQL adicional a los filtros de aplicación.

