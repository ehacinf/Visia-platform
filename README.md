# VIS IA Platform

Núcleo SaaS multiempresa para administrar instalaciones, dispositivos, eventos e incidentes generados por VIS IA Edge. Este repositorio no procesa video ni ejecuta inferencia.

## Inicio rápido en macOS

```bash
./INICIAR_VISIA.command
```

La primera ejecución instala dependencias aisladas, crea la base local y carga datos de demostración. Luego abre <http://localhost:5173>. Credenciales: ejecutar `./scripts/show-demo-credentials.sh`.

Comandos habituales:

```bash
make dev       # iniciar
make stop      # detener
make reset     # regenerar demo
make simulator # enviar ciclo de eventos
make test      # pruebas backend y frontend
make logs      # registros
```

Con Docker instalado puede usarse PostgreSQL: `docker compose up --build`. El modo directo usa SQLite sólo como respaldo local de desarrollo; producción está diseñada para PostgreSQL.

Consulta [DESARROLLO_LOCAL](docs/DESARROLLO_LOCAL.md), [ARQUITECTURA](docs/ARQUITECTURA.md) y [ESTADO_ACTUAL](docs/ESTADO_ACTUAL.md).

