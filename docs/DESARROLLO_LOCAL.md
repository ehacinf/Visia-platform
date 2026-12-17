# Desarrollo local

## Modo directo (disponible en este Mac)
`./INICIAR_VISIA.command`; detener con `make stop`; registros con `make logs`; reiniciar demo con `make reset`.

## PostgreSQL con Docker
Instalar Docker Desktop por decisión del propietario y ejecutar `docker compose up --build`. Los puertos sólo se publican en loopback.

Las variables se documentan en `.env.example`. Nunca versionar `.env`. La API expone documentación local en <http://127.0.0.1:8000/docs>.

