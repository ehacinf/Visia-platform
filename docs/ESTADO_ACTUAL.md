# Estado actual

Fecha: 2026-12-18.

P0 implementa un recorrido funcional local: autenticación, selección de organización/instalación, dashboard, infraestructura, eventos, incidentes, notificaciones, administración y simulador. La API aplica permisos y aislamiento por organización. Los datos demo persisten localmente.

Integración con Edge: **simulada**, no validada con hardware. PostgreSQL: **configurado**, no ejecutado en este Mac por ausencia de Docker. SQLite: **ejecutable y probado localmente**.

Ingesta Edge (rama `edge-plt03-plt02`, **sin fusionar**, pendiente de validación conjunta con VIS IA Edge): credencial por dispositivo con hash; rotación programada con gracia de 24 h y máximo dos credenciales; revocación de emergencia e individual; todo auditado y sólo por API (sin UI). Cámaras validadas contra organización, instalación y dispositivo en eventos, evidencias y telemetría. Lotes con rechazo parcial. La credencial demo sigue funcionando para `edge-demo-01` fuera de producción. Bases existentes: ejecutar `alembic upgrade head` y `python -m app.seed` (o `make reset`).

Resultado verificado el 18-dic-2026: backend 27/27 (incluye migraciones), frontend 2/2, build de producción, simulador (11 escenarios) y E2E Playwright 1/1 contra una API real local. La auditoría npm corresponde al 17-dic-2026.

Revisar `BACKLOG.md` para alcance parcial y `PRUEBAS.md` para evidencia verificable.

