# Informe · PLT-02 y PLT-03 (integración Edge)

Fecha: 2026-12-18. Rama: `edge-plt03-plt02` (sin fusionar con `main`, sin publicar). Estado: implementado y probado en Platform; **pendiente de validación conjunta con VIS IA Edge**.

## Cambios

1. **Credencial por dispositivo (PLT-03).** Se eliminó la clave global. Cada dispositivo tiene su propia clave (`vdk_` + 256 bits de `secrets`), guardada sólo como hash SHA-256. La clave determina organización, instalación y dispositivo; cualquier discrepancia o clave inválida, revocada o vencida responde 401 genérico.
2. **Rotación programada con gracia.** La credencial anterior sigue válida 24 h (configurable 0–168 con `VISIA_DEVICE_CREDENTIAL_GRACE_HOURS`), con un máximo de dos utilizables por dispositivo; en gracia se conserva la que el equipo usó por última vez. La revocación de emergencia es inmediata y total; hay además revocación individual para cerrar la gracia. Se registra `last_used_at`.
3. **Trazabilidad y no exposición.** Emisión, rotación y revocación auditadas con usuario, credencial, pista de clave y plazos, sin la clave. La clave sólo aparece en la respuesta de emisión (`Cache-Control: no-store`); ni listados, ni auditoría, ni logs, ni el repositorio la contienen (verificado en pruebas y con `git grep`). La clave demo `visia-edge-demo-local` está en el repositorio a propósito: es una credencial de laboratorio exclusiva de `edge-demo-01`, rechazada en producción.
4. **Pertenencia de cámaras.** Eventos, evidencias y telemetría aceptan sólo cámaras de la organización, instalación y dispositivo autenticados.
5. **Lote con rechazos parciales (PLT-02).** Los eventos con cámara no autorizada se informan en `rejected` y los válidos se guardan.
6. **Migraciones** `0002` (tabla `device_credentials`) y `0003` (`expires_at`, `last_used_at`); seed idempotente que añade la credencial demo a bases existentes.
7. **Documentación:** `CONTRATOS.md`, `APROVISIONAMIENTO_EDGE.md`, ADR-006 a ADR-008, estado, backlog, pruebas y changelog.

## Cambios de contrato con Edge

| Antes (0.1.0) | Ahora |
|---|---|
| Clave global `visia-edge-demo-local` | Clave propia por dispositivo; la demo sólo vale para `edge-demo-01` fuera de producción |
| Organización/instalación/dispositivo desconocidos: 404 | 401 genérico (lote completo) |
| Cámara desconocida: 404 y lote descartado | Evento en `rejected` (`unknown_camera`), resto aceptado |
| Cámara de otro dispositivo o instalación aceptada | Rechazada como `unknown_camera` |
| — | `evidence_camera_mismatch` si la evidencia declara otra cámara |
| Heartbeat actualizaba cualquier cámara de la organización | Sólo cámaras del dispositivo; `cameras_rejected` (aditivo) |

## Resultados de pruebas (18-dic-2026)

- Backend: 27/27 (23 nuevas de credenciales, aislamiento, lote y migraciones).
- Frontend: 2/2; build de producción aprobado.
- Migraciones: base nueva y copia de una base 0.1.0 sembrada (upgrade, downgrade, upgrade, seed).
- Simulador: 11/11 escenarios con 200 contra API real local; rotación real con clave emitida y clave demo en gracia.
- Playwright E2E: 1/1 (se reinstaló Chromium en `apps/web/.playwright`, ignorado por git).

## Commits

`7a79a34` credencial por dispositivo y rechazos parciales · `800609c` documentación inicial · `865981b` gracia y pertenencia de cámaras · `ef9492b` conservar la credencial en uso al rotar · commit final de documentación e informe.

## Riesgos y pendientes

- **Comportamiento de Edge ante 401 y ante `rejected`/`cameras_rejected`:** confirmar en la validación conjunta que Edge no pierde eventos con 401 y que registra los rechazos. El cliente Edge actual documenta el comportamiento 404 anterior.
- **La rotación exige reiniciar Edge**, porque lee la clave al arrancar. Con 24 h de gracia hay margen, pero el reinicio debe planificarse.
- **Sin UI**: registrar dispositivos y cámaras y gestionar credenciales requiere la API; riesgo de error operativo hasta que exista la pantalla.
- **Sin limitación de intentos** en los endpoints Edge (fuerza bruta inviable con 256 bits, pero sin protección ante abuso de carga).
- **Hash SHA-256 sin sal:** adecuado para claves aleatorias; no lo es para la clave demo, que es pública por diseño y está restringida a laboratorio.
- **Máximo de dos credenciales:** garantizado en la aplicación con bloqueo de fila en PostgreSQL; no hay restricción equivalente en la base de datos. PostgreSQL no se ha ejecutado en este Mac (ADR-003): las pruebas usan SQLite.
- **Bases locales existentes** deben migrarse (`alembic upgrade head` + `python -m app.seed`, o `make reset`) antes de arrancar la API.
- **HTTP en laboratorio:** la clave viaja sin cifrar en la red local; en terreno sólo HTTPS.
