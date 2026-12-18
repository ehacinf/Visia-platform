from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.core.security import device_key_hint, hash_device_key, hash_password
from app.db.session import SessionLocal
from app.domain.models import *

PASSWORD="VisiaDemo2026!"
# Credencial propia del dispositivo demo edge-demo-01, marcada is_demo: la usan el simulador y Edge en laboratorio. Se rechaza con VISIA_ENV=production.
DEMO_DEVICE_REF="edge-demo-01"; DEMO_DEVICE_KEY="visia-edge-demo-local"
PERMISSIONS=["sites.manage","users.view","users.manage","modules.manage","devices.view","devices.manage","events.view","incidents.view","incidents.manage","audit.view"]

def seed():
    db=SessionLocal()
    if db.scalar(select(Organization).limit(1)):
        ensure_demo_device_credential(db); db.commit(); db.close(); return
    demo=Organization(name="Logística Horizonte",slug="logistica-horizonte",external_ref="demo-org-primary"); andes=Organization(name="Operaciones Andes",slug="operaciones-andes",external_ref="demo-org-isolation"); db.add_all([demo,andes]); db.flush()
    warehouse=Site(organization_id=demo.id,name="Bodega Principal",code="bodega-principal"); secondary=Site(organization_id=demo.id,name="Bodega Norte",code="bodega-norte"); mine=Site(organization_id=andes.id,name="Planta Cordillera",code="planta-cordillera"); db.add_all([warehouse,secondary,mine]); db.flush()
    admin=User(email="admin@demo.visia",full_name="Camila Torres",password_hash=hash_password(PASSWORD)); operator=User(email="operador@demo.visia",full_name="Diego Soto",password_hash=hash_password(PASSWORD)); auditor=User(email="auditor@andes.visia",full_name="Antonia Rojas",password_hash=hash_password(PASSWORD)); db.add_all([admin,operator,auditor]); db.flush()
    db.add_all([Membership(user_id=admin.id,organization_id=demo.id,role="company_admin",permissions=["*"],site_ids=[]),Membership(user_id=operator.id,organization_id=demo.id,role="operator",permissions=["devices.view","events.view","incidents.view","incidents.manage"],site_ids=[warehouse.id]),Membership(user_id=auditor.id,organization_id=andes.id,role="auditor",permissions=["devices.view","events.view","incidents.view","audit.view"],site_ids=[])]); db.flush()
    modules=[("core","Núcleo operacional","Organizaciones, usuarios, instalaciones y auditoría"),("security","Seguridad","Eventos e incidentes de seguridad"),("inventory","Bodega e inventario","Base extensible para observaciones y movimientos"),("environment","Monitoreo ambiental","Telemetría ambiental extensible"),("safety","Prevención de riesgos","Flujos de prevención y cumplimiento"),("analytics","Analítica operacional","Indicadores y análisis operacionales")]
    for module_id,name,description in modules:
        db.add(ModuleRegistration(id=module_id,name=name,description=description,version="0.1.0",status="available" if module_id in {"core","security"} else "planned",manifest={"permissions":PERMISSIONS if module_id=="core" else [],"routes":[],"navigation":[]}))
    db.flush(); db.add_all([ModuleEnablement(organization_id=demo.id,module_id="core",enabled=True),ModuleEnablement(organization_id=demo.id,module_id="security",enabled=True),ModuleEnablement(organization_id=andes.id,module_id="core",enabled=True)])
    device=Device(organization_id=demo.id,site_id=warehouse.id,name="Edge Bodega 01",external_ref="edge-demo-01",status=HealthStatus.ONLINE,last_seen_at=datetime.now(timezone.utc),cpu_percent=31,memory_percent=46,temperature_c=52,storage_percent=38,capabilities={"accelerators":["simulated"],"models":[{"name":"detector-general","version":"demo-1"}]},config_version="3")
    device2=Device(organization_id=andes.id,site_id=mine.id,name="Edge Andes 01",external_ref="edge-andes-01",status=HealthStatus.ONLINE,last_seen_at=datetime.now(timezone.utc),cpu_percent=21,memory_percent=35,temperature_c=48,storage_percent=28,capabilities={"accelerators":["simulated"]}); db.add_all([device,device2]); db.flush()
    cameras=[]
    for idx,(name,area) in enumerate([("Acceso norte","Acceso"),("Pasillo central","Almacenamiento"),("Muelle de carga","Despacho"),("Patio exterior","Perímetro")],1): cameras.append(Camera(organization_id=demo.id,site_id=warehouse.id,device_id=device.id,name=name,external_ref=f"camera-{idx:02d}",area=area,status=HealthStatus.ONLINE,analysis_status="running",last_frame_at=datetime.now(timezone.utc)))
    andes_cam=Camera(organization_id=andes.id,site_id=mine.id,device_id=device2.id,name="Acceso planta",external_ref="andes-camera-01",area="Acceso",status=HealthStatus.ONLINE,analysis_status="running",last_frame_at=datetime.now(timezone.utc)); db.add_all(cameras+[andes_cam]); db.flush()
    for idx,event_type in enumerate(["intrusion","dwell","line"]):
        occurred=datetime.now(timezone.utc)-timedelta(hours=idx+1); event=Event(organization_id=demo.id,site_id=warehouse.id,device_id=device.id,camera_id=cameras[idx].id,source_event_id=f"demo-history-{idx+1}",event_type=event_type,severity="high" if idx==0 else "medium",occurred_at=occurred,original_payload={"event_id":f"demo-history-{idx+1}","type":event_type,"simulated":True}); db.add(event); db.flush(); incident=Incident(organization_id=demo.id,site_id=warehouse.id,event_id=event.id,title={"intrusion":"Intrusión detectada","dwell":"Permanencia prolongada","line":"Cruce de línea"}[event_type],severity=event.severity,status=IncidentStatus.OPEN if idx<2 else IncidentStatus.CLOSED,verdict=None if idx<2 else "Movimiento autorizado"); db.add(incident); db.flush(); db.add(Evidence(organization_id=demo.id,event_id=event.id,kind="snapshot",status="available",storage_ref=f"demo://evidence/{idx+1}",metadata_json={"simulated":True})); db.add(Notification(organization_id=demo.id,user_id=admin.id,site_id=warehouse.id,incident_id=incident.id,title=incident.title,category="incident",severity=incident.severity,read=idx==2))
    ensure_demo_device_credential(db); db.commit(); db.close()

def ensure_demo_device_credential(db):
    """Idempotente: también completa bases sembradas antes de PLT-03. No reactiva la credencial demo si fue revocada."""
    org=db.scalar(select(Organization).where(Organization.slug=="logistica-horizonte"))
    device=org and db.scalar(select(Device).where(Device.organization_id==org.id,Device.external_ref==DEMO_DEVICE_REF))
    if not device or db.scalar(select(DeviceCredential).where(DeviceCredential.key_hash==hash_device_key(DEMO_DEVICE_KEY))): return
    db.add(DeviceCredential(organization_id=org.id,device_id=device.id,key_hash=hash_device_key(DEMO_DEVICE_KEY),key_hint=device_key_hint(DEMO_DEVICE_KEY),is_demo=True))

if __name__=="__main__": seed()

