# Guía de módulos

1. Registra identificador estable, versión, descripción, dependencias, permisos, rutas, navegación y esquema de configuración.
2. Añade permisos al catálogo y protégelos en la ruta backend; no confíes en el frontend.
3. Crea la pantalla con estados carga, vacío y error; usa componentes del sistema visual.
4. Incluye la ruta sólo si el módulo está habilitado y el usuario posee permiso.
5. Para un tipo de evento nuevo, conserva el payload original, valida versión y agrega su transformación administrativa sin efectos irreversibles.
6. Agrega pruebas de aislamiento, autorización y navegación; actualiza estado, contratos y changelog.

Botones y pantallas sólo deben mostrarse si ejecutan una acción disponible. Una función futura debe quedar en backlog, no como control inerte.

