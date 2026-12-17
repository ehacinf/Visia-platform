# Informe de entrega · VIS IA Platform P0

## Resumen ejecutivo

Se construyó un núcleo full-stack independiente, modular y multiempresa. El recorrido integrado permite iniciar sesión, consultar operación, administrar instalaciones y usuarios, revisar infraestructura, recibir eventos simulados idempotentes, gestionar incidentes y consumir notificaciones internas. No se modificó VIS IA Edge.

## Arquitectura y ubicación

Destino: `~/Desktop/VisIA/visia-platform/`.

- React + TypeScript + Vite + Tailwind + Lucide.
- FastAPI + Pydantic + SQLAlchemy + Alembic.
- PostgreSQL mediante Compose; SQLite sólo como respaldo directo de desarrollo.
- Simulador Edge independiente por HTTP.
- Monolito modular con separación API, dominio, persistencia, servicios e interfaz.

## Terminado y probado

- Autenticación, hash Argon2, sesión firmada, cierre y perfil.
- Organizaciones, instalaciones, usuarios, roles y permisos.
- Aislamiento backend por membresía y organización, con prueba automatizada.
- Registro/habilitación de módulos y control backend/frontend.
- Dispositivos, cámaras, estados diferenciados y telemetría.
- Ingesta por lotes, deduplicación, payload original y evidencias por metadatos.
- Incidentes: detalle, reconocimiento, falsa alarma, comentario y cierre.
- Notificaciones internas y lectura.
- Dashboard alimentado por API.
- Simulación de intrusión, permanencia, línea, temperatura, almacenamiento, desconexión, recuperación y duplicados.
- Diseño oscuro/claro, navegación adaptable y estados accesibles.

## Parcial

- Recuperación de contraseña e invitación: mecanismo backend/local pendiente de pantalla y correo.
- Configuraciones: versión visible; distribución y ACK completos pendientes.
- Evidencias: metadatos/estado listos; almacenamiento binario y clips pendientes.
- Salud: estado actual listo; series históricas pendientes.
- Módulos especializados registrados, sin lógica vertical completa por restricción de P0.

## Pruebas

- Pytest: 4 aprobadas.
- Vitest: 2 aprobadas.
- Playwright: 1 flujo crítico aprobado.
- Build TypeScript/Vite: aprobado.
- npm audit: 0 vulnerabilidades conocidas tras retirar una dependencia no usada.
- Simulador: deduplicación y recuperación comprobadas contra la API local.
- PostgreSQL y hardware Edge real: no probados; no deben declararse integrados.

## Acceso local

Ejecutar `./INICIAR_VISIA.command` y abrir <http://localhost:5173>. Las credenciales se consultan con `./scripts/show-demo-credentials.sh`. Detener con `make stop`, regenerar con `make reset` y revisar registros con `make logs`.

## Riesgos y decisiones pendientes

- Docker no está instalado: Compose/PostgreSQL requiere instalación autorizada por el propietario.
- Antes de producción: cookies HttpOnly, refresh/revocación, rotación de secretos, rate limiting distribuido, RLS PostgreSQL, almacenamiento cifrado y política de retención.
- Cerrar contrato Edge v1 sólo después de conformidad conjunta y prueba física.
- Definir almacenamiento de evidencias, enrolamiento de dispositivos y autorización extraordinaria de soporte VIS IA.

## Evidencia visual

- `docs/evidencias/01-dashboard.jpg`
- `docs/evidencias/02-infraestructura.jpg`
- `docs/evidencias/03-incidente.jpg`

## Recomendación siguiente

Instalar Docker Desktop, ejecutar la suite sobre PostgreSQL y cerrar P0.3/P0.6 con recuperación de contraseña, enrolamiento/rotación de dispositivo, configuraciones versionadas y pruebas de conformidad Edge antes de ampliar módulos verticales.
