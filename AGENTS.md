# Instrucciones para agentes

Lee primero `docs/ARQUITECTURA.md`, `docs/ESTADO_ACTUAL.md`, `docs/DECISIONES.md` y `docs/BACKLOG.md`. La orden vigente y esos documentos compartidos son la fuente de verdad.

- Mantén el monolito modular y el aislamiento por `organization_id` en toda consulta de negocio.
- No implementes inferencia de video en Platform ni modifiques VIS IA Edge.
- Ninguna función visible puede ser decorativa: ocúltala o marca su estado real.
- Registra decisiones en `docs/DECISIONES.md` y actualiza estado, pruebas y changelog.
- Usa identificadores UUID internos; separa nombres visibles y referencias externas.
- Ejecuta las pruebas relevantes antes de declarar trabajo terminado.

