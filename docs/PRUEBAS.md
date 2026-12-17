# Pruebas

- Pytest: 4 pruebas aprobadas: autenticación/dashboard, aislamiento entre organizaciones, deduplicación/ciclo de incidente y creación de instalación.
- Vitest: 2 pruebas aprobadas de presentación de estados.
- Playwright: 1 flujo crítico aprobado: login, dashboard, historial y detalle de incidente (requiere servicios iniciados).
- Build TypeScript: valida tipos y empaquetado.

Ejecutar `make test`. Para E2E: iniciar los servicios, ejecutar `PLAYWRIGHT_BROWSERS_PATH=.playwright npx playwright install chromium` una vez y luego `PLAYWRIGHT_BROWSERS_PATH=.playwright npm run e2e` en `apps/web`. El simulador permite una prueba manual reproducible con `make simulator`.

El 17-dic-2026 también se comprobaron contra la API los escenarios `duplicate` y `recovery`: el reenvío fue clasificado como duplicado y ambos heartbeats fueron aceptados. Evidencias visuales: `docs/evidencias/`.

