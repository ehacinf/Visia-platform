# Arquitectura

VIS IA Platform es un monolito modular desplegable como tres procesos: SPA React, API FastAPI y PostgreSQL. El simulador es un cliente independiente del contrato Edge.

```text
React/Vite ──HTTP/JSON── FastAPI
                          ├─ autenticación y autorización
Simulador Edge ───────────├─ organizaciones e instalaciones
                          ├─ infraestructura y módulos
                          ├─ eventos/incidentes/evidencias
                          └─ SQLAlchemy ── PostgreSQL
```

La API separa rutas (`api`), dominio/modelos (`domain`), persistencia (`db`), configuración transversal (`core`) y servicios de aplicación (`services`). Toda entidad de cliente porta `organization_id`; el contexto de organización se valida contra membresías antes de consultar o mutar.

Los eventos originales son inmutables y se deduplican por `(organization_id, source_event_id)`. Incidentes contienen la interpretación y el flujo administrativo. La habilitación de módulos se resuelve en backend y se devuelve al frontend para controlar permisos, rutas y navegación.

Los archivos de evidencia se abstraen mediante referencias; en P0 no se exponen binarios ni servicios externos. Las integraciones futuras (correo, SMS, WhatsApp, push, objetos) se implementarán detrás de puertos de infraestructura.

