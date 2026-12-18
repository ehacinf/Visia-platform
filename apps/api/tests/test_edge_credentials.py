"""PLT-03 (credencial por dispositivo) y PLT-02 (lote con rechazos parciales)."""
import uuid
from sqlalchemy import select
from app.core.config import settings
from app.core.security import hash_device_key
from app.db.session import SessionLocal
from app.domain.models import AuditLog, Device, DeviceCredential, Event, Organization

DEMO={"X-Device-Key":"visia-edge-demo-local"}
ORG="logistica-horizonte"; SITE="bodega-principal"

def login(client,email):
    token=client.post("/api/v1/auth/login",json={"email":email,"password":"VisiaDemo2026!"}).json()["access_token"]
    me=client.get("/api/v1/auth/me",headers={"Authorization":f"Bearer {token}"}).json()
    return {"Authorization":f"Bearer {token}","X-Organization-Id":me["memberships"][0]["organization"]["id"]}

def heartbeat(device_ref,org=ORG,site=SITE):
    return {"organization_ref":org,"site_ref":site,"device_ref":device_ref,"timestamp":"2026-12-18T12:00:00Z","connected":True}

def batch(events,org=ORG,site=SITE):
    return {"organization_ref":org,"site_ref":site,"events":events}

def event(device_ref="edge-demo-01",camera_ref="camera-01",event_id=None):
    return {"event_id":event_id or f"test-{uuid.uuid4()}","event_type":"line","occurred_at":"2026-12-18T12:00:00Z","device_ref":device_ref,"camera_ref":camera_ref}

LAB={}
LAB_ORG="lab-plt03"; LAB_SITE="lab-site"

def lab(client,admin):
    """Organización propia de estas pruebas: no altera los conteos de la organización demo que verifican otras pruebas."""
    if not LAB:
        org=client.post("/api/v1/organizations",json={"name":"Laboratorio PLT-03","slug":LAB_ORG},headers=admin); assert org.status_code==200
        headers={**admin,"X-Organization-Id":org.json()["id"]}
        site=client.post("/api/v1/sites",json={"name":"Sitio laboratorio","code":LAB_SITE},headers=headers); assert site.status_code==200
        LAB.update(headers=headers,site_id=site.json()["id"])
    return LAB["headers"]

def new_device(client,admin,ref):
    headers=lab(client,admin)
    response=client.post("/api/v1/devices",json={"site_id":LAB["site_id"],"name":f"Edge {ref}","external_ref":ref},headers=headers); assert response.status_code==200
    return response.json()["id"]

def lab_heartbeat(device_ref): return heartbeat(device_ref,org=LAB_ORG,site=LAB_SITE)

def issue(client,admin,device_id):
    response=client.post(f"/api/v1/devices/{device_id}/credentials",headers=lab(client,admin)); assert response.status_code==200
    return response.json()

def test_valid_demo_key_accepts_heartbeat_and_batch(client):
    assert client.post("/api/v1/edge/heartbeat",json=heartbeat("edge-demo-01"),headers=DEMO).status_code==200
    response=client.post("/api/v1/edge/events/batch",json=batch([event()]),headers=DEMO)
    assert response.status_code==200 and response.json()["accepted_count"]==1 and response.json()["rejected"]==[]

def test_issued_key_is_shown_once_and_stored_only_as_hash(client,admin):
    device_id=new_device(client,admin,"edge-hash-01"); issued=issue(client,admin,device_id); key=issued["device_key"]; headers=lab(client,admin)
    assert key.startswith("vdk_") and len(key)>40 and "key_hash" not in issued
    with SessionLocal() as db:
        stored=db.scalar(select(DeviceCredential).where(DeviceCredential.id==issued["id"]))
        assert stored.key_hash==hash_device_key(key) and key not in stored.key_hash and not stored.is_demo
        audit=db.scalar(select(AuditLog).where(AuditLog.action=="device.credential.issue",AuditLog.entity_id==device_id))
        assert audit and key not in str(audit.details) and audit.details["credential_id"]==issued["id"]
    listed=client.get(f"/api/v1/devices/{device_id}/credentials",headers=headers).json()
    assert len(listed)==1 and "device_key" not in listed[0] and "key_hash" not in listed[0] and listed[0]["active"]
    assert all("key_hash" not in str(d) for d in client.get("/api/v1/devices",headers=headers).json())
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-hash-01"),headers={"X-Device-Key":key}).status_code==200

def test_key_of_another_device_is_rejected(client,admin):
    device_id=new_device(client,admin,"edge-other-01"); other={"X-Device-Key":issue(client,admin,device_id)["device_key"]}
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-other-01"),headers=other).status_code==200
    for path,body in [("/heartbeat",heartbeat("edge-demo-01")),("/events/batch",batch([event("edge-demo-01")]))]:
        response=client.post(f"/api/v1/edge{path}",json=body,headers=other)
        assert response.status_code==401 and response.json()["detail"]=="Credencial de dispositivo inválida"
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-other-01"),headers=DEMO).status_code==401
    # Un lote que mezcla eventos propios con eventos a nombre de otro dispositivo se rechaza completo.
    sibling_id=new_device(client,admin,"edge-other-02"); issue(client,admin,sibling_id)
    mixed=batch([event("edge-other-01",None),event("edge-other-02",None)],org=LAB_ORG,site=LAB_SITE)
    assert client.post("/api/v1/edge/events/batch",json=mixed,headers=other).status_code==401
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-other-02"),headers=other).status_code==401
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-other-01"),headers={"X-Device-Key":"clave-inexistente"}).status_code==401

def test_revoked_key_is_rejected(client,admin):
    device_id=new_device(client,admin,"edge-revoke-01"); headers={"X-Device-Key":issue(client,admin,device_id)["device_key"]}; manage=lab(client,admin)
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-revoke-01"),headers=headers).status_code==200
    revoked=client.delete(f"/api/v1/devices/{device_id}/credentials",headers=manage)
    assert revoked.status_code==200 and revoked.json()["revoked"]==1
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-revoke-01"),headers=headers).status_code==401
    assert client.get(f"/api/v1/devices/{device_id}/credentials",headers=manage).json()[0]["active"] is False
    with SessionLocal() as db: assert db.scalar(select(AuditLog).where(AuditLog.action=="device.credential.revoke",AuditLog.entity_id==device_id))

def test_rotation_invalidates_previous_key(client,admin):
    device_id=new_device(client,admin,"edge-rotate-01"); first=issue(client,admin,device_id); second=issue(client,admin,device_id)
    assert first["device_key"]!=second["device_key"]
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-rotate-01"),headers={"X-Device-Key":first["device_key"]}).status_code==401
    assert client.post("/api/v1/edge/heartbeat",json=lab_heartbeat("edge-rotate-01"),headers={"X-Device-Key":second["device_key"]}).status_code==200
    listed={c["id"]:c["active"] for c in client.get(f"/api/v1/devices/{device_id}/credentials",headers=lab(client,admin)).json()}
    assert listed=={first["id"]:False,second["id"]:True}
    with SessionLocal() as db:
        audit=db.scalar(select(AuditLog).where(AuditLog.action=="device.credential.rotate",AuditLog.entity_id==device_id))
        assert audit.details=={"credential_id":second["id"],"revoked_credential_ids":[first["id"]]}

def test_credential_management_requires_permission_and_same_organization(client,admin):
    operator=login(client,"operador@demo.visia"); demo_device=next(d for d in client.get("/api/v1/devices",headers=admin).json() if d["external_ref"]=="edge-demo-01")
    assert client.post(f"/api/v1/devices/{demo_device['id']}/credentials",headers=operator).status_code==403
    assert client.delete(f"/api/v1/devices/{demo_device['id']}/credentials",headers=operator).status_code==403
    with SessionLocal() as db:
        andes=db.scalar(select(Organization).where(Organization.slug=="operaciones-andes"))
        andes_device=db.scalar(select(Device).where(Device.organization_id==andes.id))
    assert client.post(f"/api/v1/devices/{andes_device.id}/credentials",headers=admin).status_code==404
    assert client.get(f"/api/v1/devices/{andes_device.id}/credentials",headers=admin).status_code==404

def test_organization_isolation_between_device_keys(client,admin):
    andes_key="test-andes-key-"+uuid.uuid4().hex
    with SessionLocal() as db:
        andes=db.scalar(select(Organization).where(Organization.slug=="operaciones-andes")); device=db.scalar(select(Device).where(Device.organization_id==andes.id))
        db.add(DeviceCredential(organization_id=andes.id,device_id=device.id,key_hash=hash_device_key(andes_key),key_hint="…test")); db.commit()
    andes_headers={"X-Device-Key":andes_key}
    # La clave de Andes no puede escribir en Logística Horizonte, ni la demo en Andes.
    assert client.post("/api/v1/edge/events/batch",json=batch([event("edge-andes-01",None)]),headers=andes_headers).status_code==401
    assert client.post("/api/v1/edge/events/batch",json=batch([event("edge-demo-01")]),headers=andes_headers).status_code==401
    andes_batch=batch([event("edge-andes-01","andes-camera-01")],org="operaciones-andes",site="planta-cordillera")
    assert client.post("/api/v1/edge/events/batch",json=andes_batch,headers=DEMO).status_code==401
    response=client.post("/api/v1/edge/events/batch",json=andes_batch,headers=andes_headers)
    assert response.status_code==200 and response.json()["accepted_count"]==1
    # Una cámara de otra organización es desconocida para este dispositivo.
    foreign=client.post("/api/v1/edge/events/batch",json=batch([event("edge-andes-01","camera-01")],org="operaciones-andes",site="planta-cordillera"),headers=andes_headers)
    assert foreign.json()["rejected"][0]["reason"]=="unknown_camera"
    event_id=andes_batch["events"][0]["event_id"]
    assert all(e["source_event_id"]!=event_id for e in client.get("/api/v1/events",headers=admin).json())

def test_unknown_organization_site_or_device_fails_whole_batch(client):
    for body in [batch([event()],org="no-existe"),batch([event()],site="no-existe"),batch([event(),event("edge-no-existe")])]:
        ids=[e["event_id"] for e in body["events"]]
        assert client.post("/api/v1/edge/events/batch",json=body,headers=DEMO).status_code==401
        with SessionLocal() as db: assert not db.scalars(select(Event).where(Event.source_event_id.in_(ids))).all()

def test_mixed_batch_accepts_valid_events_and_reports_rejected(client):
    valid=event(camera_ref="camera-02"); no_camera=event(camera_ref=None); unknown=event(camera_ref="camera-99")
    response=client.post("/api/v1/edge/events/batch",json=batch([valid,unknown,no_camera]),headers=DEMO)
    assert response.status_code==200
    assert response.json()=={"accepted":[valid["event_id"],no_camera["event_id"]],"duplicates":[],"rejected":[{"event_id":unknown["event_id"],"reason":"unknown_camera"}],"accepted_count":2}
    with SessionLocal() as db:
        stored={e.source_event_id for e in db.scalars(select(Event).where(Event.source_event_id.in_([valid["event_id"],unknown["event_id"],no_camera["event_id"]])))}
    assert stored=={valid["event_id"],no_camera["event_id"]}
    # Reenvío del mismo lote: los aceptados pasan a duplicados y el rechazado se vuelve a informar.
    again=client.post("/api/v1/edge/events/batch",json=batch([valid,unknown,no_camera]),headers=DEMO).json()
    assert again=={"accepted":[],"duplicates":[valid["event_id"],no_camera["event_id"]],"rejected":[{"event_id":unknown["event_id"],"reason":"unknown_camera"}],"accepted_count":0}

def test_duplicate_within_same_batch(client):
    item=event()
    response=client.post("/api/v1/edge/events/batch",json=batch([item,dict(item)]),headers=DEMO).json()
    assert response["accepted"]==[item["event_id"]] and response["duplicates"]==[item["event_id"]] and response["accepted_count"]==1

def test_demo_credential_rejected_in_production(client,monkeypatch):
    monkeypatch.setattr(settings,"env","production")
    assert client.post("/api/v1/edge/heartbeat",json=heartbeat("edge-demo-01"),headers=DEMO).status_code==401
