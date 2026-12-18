# Estado actual

Fecha: 2026-12-18.

P0 implementa un recorrido funcional local: autenticación, selección de organización/instalación, dashboard, infraestructura, eventos, incidentes, notificaciones, administración y simulador. La API aplica permisos y aislamiento por organización. Los datos demo persisten localmente.

Integración con Edge: **simulada**, no validada con hardware. PostgreSQL: **configurado**, no ejecutado en este Mac por ausencia de Docker. SQLite: **ejecutable y probado localmente**.

Ingesta Edge (rama `edge-plt03-plt02`): credencial por dispositivo con hash, emisión/rotación/revocación auditadas por API (sin UI todavía) y lotes con rechazo parcial por cámara desconocida. La credencial demo sigue funcionando para `edge-demo-01` fuera de producción. Bases existentes: ejecutar `alembic upgrade head` y `python -m app.seed` (o `make reset`) para crear la tabla y la credencial demo.

Resultado verificado: backend 15/15, frontend 2/2, build de producción aprobado (18-dic-2026). E2E 1/1 y auditoría npm corresponden a la verificación del 17-dic-2026.

Revisar `BACKLOG.md` para alcance parcial y `PRUEBAS.md` para evidencia verificable.

