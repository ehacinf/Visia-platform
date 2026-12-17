# Simulador Edge

Cliente independiente, sin hardware, que envía heartbeats y eventos válidos a Platform.

```bash
../apps/api/.venv/bin/python simulate.py --scenario cycle
```

Escenarios disponibles: `connected`, `disconnected`, `camera-offline`, `intrusion`, `dwell`, `line`, `overtemperature`, `storage-low`, `duplicate`, `recovery` y `cycle`.

