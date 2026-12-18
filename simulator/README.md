# Simulador Edge

Cliente independiente, sin hardware, que envía heartbeats y eventos válidos a Platform.

```bash
../apps/api/.venv/bin/python simulate.py --scenario cycle
```

Escenarios disponibles: `connected`, `disconnected`, `camera-offline`, `intrusion`, `dwell`, `line`, `overtemperature`, `storage-low`, `duplicate`, `recovery` y `cycle`.


El simulador se autentica como el dispositivo `edge-demo-01` con su credencial de demostración (`visia-edge-demo-local`, sembrada por `app.seed` y rechazada con `VISIA_ENV=production`). Para usar una clave emitida con `POST /api/v1/devices/{device_id}/credentials`, exportar `VISIA_DEVICE_KEY`; `VISIA_EDGE_URL` cambia la URL base. Si la credencial demo fue revocada o rotada, el simulador recibe 401.
