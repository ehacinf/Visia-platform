# Pruebas

- Pytest: 27 pruebas aprobadas (18-dic-2026).
  - `test_platform.py` (4): autenticación/dashboard, aislamiento entre organizaciones, deduplicación/ciclo de incidente y creación de instalación.
  - `test_edge_credentials.py` (23, PLT-03/PLT-02):
    - Credenciales: clave demo válida; clave emitida una vez, guardada sólo como hash y auditada; clave de otro dispositivo; clave revocada; permiso `devices.manage` y gestión entre organizaciones; credencial demo rechazada en producción.
    - Rotación: gracia de 24 h y vencimiento; máximo dos utilizables; se conserva la clave en uso si una emitida se pierde; gracia 0; revocación de emergencia incluye gracia; revocación individual; `last_used_at` sólo en éxito.
    - Aislamiento negativo: claves de organizaciones distintas; organización/instalación/dispositivo desconocidos (lote completo 401); cámara de otro dispositivo de la misma instalación, de otra instalación y de otra organización; dispositivo declarándose en otra instalación; heartbeat que no altera cámaras ajenas; evidencia con otra cámara.
    - Lote: mixto con cámara desconocida y su reenvío; duplicados en el mismo lote.
    - Clave: generada con `secrets`, única, ausente de logs y auditoría, con `Cache-Control: no-store`.
    - Migraciones: `upgrade head`, `downgrade 0001` (equivalente a 0.1.0), nuevo `upgrade` y seed idempotente.
- Vitest: 2 pruebas aprobadas de presentación de estados.
- Playwright: 1 flujo crítico aprobado: login, dashboard, historial y detalle de incidente (requiere servicios iniciados).
- Build TypeScript: valida tipos y empaquetado.

Ejecutar `make test`. Para E2E: iniciar los servicios, ejecutar `PLAYWRIGHT_BROWSERS_PATH=.playwright npx playwright install chromium` una vez y luego `PLAYWRIGHT_BROWSERS_PATH=.playwright npm run e2e` en `apps/web`. El simulador permite una prueba manual reproducible con `make simulator`.

El 17-dic-2026 también se comprobaron contra la API los escenarios `duplicate` y `recovery`: el reenvío fue clasificado como duplicado y ambos heartbeats fueron aceptados. Evidencias visuales: `docs/evidencias/`.

El 18-dic-2026, con la rama `edge-plt03-plt02` y una API real local sobre una base temporal: los 11 escenarios del simulador respondieron 200; una clave emitida por API funcionó y la clave demo siguió funcionando en gracia; ninguna clave apareció en el log de la API; Playwright 1/1 aprobado. La migración se aplicó también sobre una copia de una base 0.1.0 ya sembrada (upgrade, downgrade, upgrade).

