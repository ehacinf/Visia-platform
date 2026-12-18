# Pruebas

- Pytest: 15 pruebas aprobadas.
  - `test_platform.py` (4): autenticación/dashboard, aislamiento entre organizaciones, deduplicación/ciclo de incidente y creación de instalación.
  - `test_edge_credentials.py` (11, PLT-03/PLT-02): clave demo válida; clave emitida mostrada una vez y guardada sólo como hash, con auditoría; clave de otro dispositivo; clave revocada; rotación; permiso `devices.manage` y gestión entre organizaciones; aislamiento entre claves de organizaciones distintas; organización/instalación/dispositivo desconocidos rechazan el lote completo; lote mixto con cámara desconocida (válidos aceptados + `rejected`) y su reenvío; duplicados dentro del mismo lote; credencial demo rechazada en producción.
- Vitest: 2 pruebas aprobadas de presentación de estados.
- Playwright: 1 flujo crítico aprobado: login, dashboard, historial y detalle de incidente (requiere servicios iniciados).
- Build TypeScript: valida tipos y empaquetado.

Ejecutar `make test`. Para E2E: iniciar los servicios, ejecutar `PLAYWRIGHT_BROWSERS_PATH=.playwright npx playwright install chromium` una vez y luego `PLAYWRIGHT_BROWSERS_PATH=.playwright npm run e2e` en `apps/web`. El simulador permite una prueba manual reproducible con `make simulator`.

El 17-dic-2026 también se comprobaron contra la API los escenarios `duplicate` y `recovery`: el reenvío fue clasificado como duplicado y ambos heartbeats fueron aceptados. Evidencias visuales: `docs/evidencias/`.

El 18-dic-2026 se verificó la migración `0002` sobre una copia de una base 0.1.0 ya sembrada (upgrade, seed idempotente con credencial demo y downgrade) y sobre una base nueva, y se ejecutaron los escenarios `cycle`, `duplicate` y `overtemperature` del simulador contra una API real local (200 en todos); con una clave errónea el simulador recibe 401.

