# Aprovisionamiento y renovación de credenciales de dispositivo Edge

Fecha: 2026-12-18. Contrato de referencia: `CONTRATOS.md` (PLT-03). Este procedimiento cubre el lado Platform y la entrega de la clave al equipo. La configuración interna de Edge se rige por su propio repositorio (`docs/operacion/EJECUCION_RECOMPUTER.md`): hoy Edge lee la clave desde `platform.device_key_file` **al arrancar**, por lo que cambiarla exige reiniciar el servicio `visia-edge`.

## Principios

- La clave en claro existe en tres lugares, sólo durante el tiempo indispensable: la respuesta de emisión, el canal de transferencia y el archivo de secretos del equipo. Platform guarda únicamente su hash.
- La clave nunca se envía por correo, chat, ticket ni captura de pantalla, ni se guarda en git, en el JSON de configuración de Edge, en variables de shell persistentes o en el historial.
- Cada emisión, rotación y revocación queda en auditoría con el usuario que la hizo. Revisarla después de cada operación.
- Fuera del laboratorio la API se publica sólo por HTTPS. En laboratorio (HTTP en la red local) la clave viaja sin cifrar: usar sólo credenciales que se revocarán antes de la instalación real.
- La credencial demo `visia-edge-demo-local` es sólo para laboratorio y se rechaza con `VISIA_ENV=production`. Antes de instalar en la bodega, el dispositivo real debe tener una credencial emitida por este procedimiento.

## Roles

- **Administrador Platform**: usuario con `devices.manage` en la organización (y acceso a la instalación). Registra el equipo y emite o revoca credenciales.
- **Técnico de terreno**: acceso SSH al reComputer con el usuario de servicio (`visia`). Instala la clave y reinicia el servicio.

Si son personas distintas, la clave se transfiere directamente del administrador al equipo (paso 3), sin pasar por el técnico.

## 1. Registro del equipo en Platform

Hoy se hace por API (la UI de Infraestructura sólo muestra el estado):

1. `POST /api/v1/devices` con `site_id`, `name` y `external_ref`. El `external_ref` es el `platform.device_ref` de Edge.
2. `POST /api/v1/cameras` por cada cámara, con `site_id` (la misma instalación), `device_id` (el equipo anterior) y `external_ref` igual a `cameras[].platform_camera_ref` de Edge. **Una cámara que no esté asignada a ese dispositivo e instalación será rechazada** en eventos y telemetría.
3. Anotar `organization_ref` (slug de la organización), `site_ref` (código de la instalación) y `device_ref` para la configuración de Edge.

## 2. Emisión de la credencial inicial

`POST /api/v1/devices/{device_id}/credentials` (permiso `devices.manage`). La respuesta incluye `device_key` **una sola vez** y lleva `Cache-Control: no-store`. Si se pierde antes de instalarla, se revoca esa credencial (`DELETE /api/v1/devices/{device_id}/credentials/{credential_id}`) y se emite otra.

## 3. Transferencia al equipo

Método recomendado: emitir y escribir el archivo en el equipo en un solo paso, sin que la clave toque el disco ni la pantalla de la estación de trabajo. Desde una estación de confianza con acceso SSH al equipo:

```bash
read -rs VISIA_TOKEN   # pegar el token de sesión del administrador; no queda en el historial
```

```bash
curl -sf -X POST "https://<platform>/api/v1/devices/<device_id>/credentials" -H "Authorization: Bearer $VISIA_TOKEN" -H "X-Organization-Id: <organization_id>" | python3 -c 'import json,sys; sys.stdout.write(json.load(sys.stdin)["device_key"])' | ssh visia@<equipo> 'umask 077; mkdir -p ~/visia-config/secrets && cat > ~/visia-config/secrets/device_key.new && mv ~/visia-config/secrets/device_key.new ~/visia-config/secrets/device_key'
```

```bash
unset VISIA_TOKEN
```

Si el comando falla después de emitir, la credencial emitida queda sin instalar: revocarla individualmente y repetir. Si no hay SSH desde la estación del administrador, usar como alternativa una bóveda del gestor de contraseñas compartida sólo con el técnico, y borrar la entrada después de instalar.

En el equipo, comprobar que el archivo pertenece al usuario de servicio y tiene permisos `600` (`ls -l ~/visia-config/secrets/device_key`), y que `platform.device_key_file` apunta a él.

## 4. Activación y verificación

1. Reiniciar Edge: `sudo systemctl restart visia-edge` (o el arranque manual de laboratorio).
2. En Platform, `GET /api/v1/devices/{device_id}/credentials`: la credencial nueva debe mostrar `last_used_at` reciente y estado `active`.
3. En Infraestructura, el dispositivo debe aparecer en línea, con sus cámaras actualizadas. Si un heartbeat devuelve `cameras_rejected` no vacío, revisar el paso 1.2.
4. En Auditoría, verificar la entrada `device.credential.issue` con el usuario correcto.

Un 401 en Edge significa clave inválida, revocada o vencida, o referencias (`organization_ref`, `site_ref`, `device_ref`) que no corresponden al dispositivo de la clave.

## 5. Renovación programada (rotación con gracia)

1. Emitir una clave nueva con el mismo comando del paso 3. La credencial que el equipo está usando pasa a `grace` y sigue funcionando durante `VISIA_DEVICE_CREDENTIAL_GRACE_HOURS` (24 h por defecto); la respuesta indica `grace_expires_at`.
2. Reiniciar Edge para que lea el archivo nuevo.
3. Verificar que la credencial nueva tiene `last_used_at` posterior al reinicio.
4. Cerrar la gracia antes de tiempo revocando la anterior: `DELETE /api/v1/devices/{device_id}/credentials/{credential_id_anterior}`. Si no se cierra, vence sola al cumplirse el plazo.

Nunca hay más de dos credenciales utilizables por dispositivo. Si se emite otra clave durante la gracia, Platform conserva la que el equipo usó por última vez y revoca la otra, de modo que una emisión fallida repetida no deja al equipo sin acceso.

## 6. Revocación de emergencia

Ante sospecha de filtración, robo o retiro del equipo: `DELETE /api/v1/devices/{device_id}/credentials`. Es inmediata e incluye credenciales en gracia; el equipo recibirá 401 desde la siguiente petición. Para reincorporarlo, repetir los pasos 2 a 4 con una clave nueva. Revisar en Auditoría la entrada `device.credential.revoke` y, si hubo filtración, los eventos recibidos desde el último uso legítimo (`last_used_at`).

## 7. Retiro definitivo

Revocar todas las credenciales (paso 6), borrar el archivo de secretos del equipo y desactivar el servicio Edge.
