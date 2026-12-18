#!/usr/bin/env python3
import argparse,json,os,sys,time,uuid
from datetime import datetime,timezone
from urllib.request import Request,urlopen

# Clave propia del dispositivo edge-demo-01 (sembrada como credencial demo). Una clave emitida desde la API se pasa con VISIA_DEVICE_KEY.
BASE=os.environ.get("VISIA_EDGE_URL","http://127.0.0.1:8000/api/v1/edge"); HEADERS={"Content-Type":"application/json","X-Device-Key":os.environ.get("VISIA_DEVICE_KEY","visia-edge-demo-local")}
def post(path,payload):
    request=Request(BASE+path,data=json.dumps(payload).encode(),headers=HEADERS,method="POST")
    with urlopen(request,timeout=10) as response: print(path,response.status,response.read().decode())
def heartbeat(connected=True,camera_offline=False,temp=52,storage=38):
    post("/heartbeat",{"organization_ref":"logistica-horizonte","site_ref":"bodega-principal","device_ref":"edge-demo-01","timestamp":datetime.now(timezone.utc).isoformat(),"connected":connected,"cpu_percent":31,"memory_percent":46,"temperature_c":temp,"storage_percent":storage,"pending_sync":0 if connected else 12,"capabilities":{"accelerators":["simulated"],"models":[{"name":"detector-general","version":"demo-1"}]},"cameras":[{"camera_ref":f"camera-{i:02d}","connected":not(camera_offline and i==3),"analysis_running":True} for i in range(1,5)]})
def event(event_type,event_id=None,severity="high",evidence_status="available"):
    eid=event_id or str(uuid.uuid4());post("/events/batch",{"organization_ref":"logistica-horizonte","site_ref":"bodega-principal","events":[{"event_id":eid,"event_type":event_type,"occurred_at":datetime.now(timezone.utc).isoformat(),"device_ref":"edge-demo-01","camera_ref":"camera-01","severity":severity,"evidence":{"kind":"snapshot","status":evidence_status,"storage_ref":f"simulator://{eid}"},"payload":{"schema_version":"1.0","simulated":True}}]});return eid
def run(name):
    if name=="connected":heartbeat()
    elif name=="disconnected":heartbeat(False)
    elif name=="camera-offline":heartbeat(camera_offline=True)
    elif name in {"intrusion","dwell","line"}:event(name)
    elif name=="overtemperature":heartbeat(temp=88);event("device_overtemperature",severity="critical")
    elif name=="storage-low":heartbeat(storage=96);event("storage_low",severity="high")
    elif name=="duplicate":eid=event("intrusion");event("intrusion",eid)
    elif name=="recovery":heartbeat(False);time.sleep(1);heartbeat(True)
    elif name=="cycle":heartbeat();event("intrusion",evidence_status="pending");heartbeat(camera_offline=True);time.sleep(1);heartbeat()
    else:raise ValueError(name)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--scenario",default="cycle");args=parser.parse_args()
    try:run(args.scenario)
    except Exception as exc:print(f"Simulación fallida: {exc}",file=sys.stderr);sys.exit(1)

