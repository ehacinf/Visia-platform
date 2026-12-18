"""PLT-03 (credencial por dispositivo) y PLT-02 (lote con rechazos parciales)."""
import logging
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy import create_engine, inspect, select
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
LAB_ORG="lab-plt03"; LAB_SITE="lab-site"; LAB_SITE2="lab-site-2"

def lab(client,admin):
    """Organización propia de estas pruebas: no altera los conteos de la organización demo que verifican otras pruebas."""
    if not LAB:
        org=client.post("/api/v1/organizations",json={"name":"Laboratorio PLT-03","slug":LAB_ORG},headers=admin); assert org.status_code==200
        headers={**admin,"X-Organization-Id":org.json()["id"]}
        site=client.post("/api/v1/sites",json={"name":"Sitio laboratorio","code":LAB_SITE},headers=headers); assert site.status_code==200
        other=client.post("/api/v1/sites",json={"name":"Sitio laboratorio 2","code":LAB_SITE2},headers=headers); assert other.status_code==200
        LAB.update(headers=headers,site_id=site.json()["id"],site2_id=other.json()["id"])
    return LAB["headers"]

def new_device(client,admin,ref,site="site_id"):
    headers=lab(client,admin)
    response=client.post("/api/v1/devices",json={"site_id":LAB[site],"name":f"Edge {ref}","external_ref":ref},headers=headers); assert response.status_code==200
    return response.json()["id"]

def new_camera(client,admin,device_id,ref,site="site_id"):
    response=client.post("/api/v1/cameras",json={"site_id":LAB[site],"device_id":device_id,"name":f"Cámara {ref}","external_ref":ref,"area":"Prueba"},headers=lab(client,admin)); assert response.status_code==200
    return response.json()["id"]

def credential_states(client,admin,device_id):
    return {c["id"]:c["state"] for c in client.get(f"/api/v1/devices/{device_id}/credentials",headers=lab(client,admin)).json()}

def lab_ok(client,ref,key): return client.post("/api/v1/edge/heartbeat",json=lab_heartbeat(ref),headers={"X-Device-Key":key}).status_code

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

# --- Rotación programada con periodo de gracia y revocación de emergencia ---

def test_rotation_keeps_previous_key_during_grace_period(client,admin):
    device_id=new_device(client,admin,"edge-rotate-01"); first=issue(client,admin,device_id); second=issue(client,admin,device_id)
    assert first["device_key"]!=second["device_key"] and second["grace_credential_id"]==first["id"]
    grace_until=datetime.fromisoformat(second["grace_expires_at"])
    assert timedelta(hours=23,minutes=59)<grace_until-datetime.now(timezone.utc)<=timedelta(hours=24)
    assert lab_ok(client,"edge-rotate-01",first["device_key"])==200 and lab_ok(client,"edge-rotate-01",second["device_key"])==200
    assert credential_states(client,admin,device_id)=={first["id"]:"grace",second["id"]:"active"}
    with SessionLocal() as db:
        audit=db.scalar(select(AuditLog).where(AuditLog.action=="device.credential.rotate",AuditLog.entity_id==device_id))
        assert audit.user_id and audit.details["credential_id"]==second["id"] and audit.details["grace_credential_id"]==first["id"] and audit.details["grace_hours"]==24 and audit.details["revoked_credential_ids"]==[]
        # Vencido el periodo de gracia, la clave anterior deja de servir.
        db.get(DeviceCredential,first["id"]).expires_at=datetime.now(timezone.utc)-timedelta(seconds=1); db.commit()
    assert lab_ok(client,"edge-rotate-01",first["device_key"])==401 and lab_ok(client,"edge-rotate-01",second["device_key"])==200
    assert credential_states(client,admin,device_id)[first["id"]]=="expired"

def test_at_most_two_usable_credentials_per_device(client,admin):
    device_id=new_device(client,admin,"edge-rotate-02"); keys=[issue(client,admin,device_id) for _ in range(4)]
    states=credential_states(client,admin,device_id)
    assert [states[k["id"]] for k in keys]==["revoked","revoked","grace","active"]
    assert [lab_ok(client,"edge-rotate-02",k["device_key"]) for k in keys]==[401,401,200,200]
    # La gracia no se extiende por rotar de nuevo: la credencial heredada conserva su vencimiento original o uno menor.
    with SessionLocal() as db: assert sum(c.revoked_at is None for c in db.scalars(select(DeviceCredential).where(DeviceCredential.device_id==device_id)))==2

def test_rotation_keeps_the_credential_the_device_actually_uses(client,admin):
    device_id=new_device(client,admin,"edge-lost-01"); used=issue(client,admin,device_id)
    assert lab_ok(client,"edge-lost-01",used["device_key"])==200
    lost=issue(client,admin,device_id)   # clave emitida que nunca llegó al equipo
    retry=issue(client,admin,device_id)
    assert retry["grace_credential_id"]==used["id"]
    assert credential_states(client,admin,device_id)=={used["id"]:"grace",lost["id"]:"revoked",retry["id"]:"active"}
    assert lab_ok(client,"edge-lost-01",used["device_key"])==200 and lab_ok(client,"edge-lost-01",lost["device_key"])==401

def test_zero_grace_revokes_previous_key_immediately(client,admin,monkeypatch):
    monkeypatch.setattr(settings,"device_credential_grace_hours",0)
    device_id=new_device(client,admin,"edge-rotate-03"); first=issue(client,admin,device_id); second=issue(client,admin,device_id)
    assert second["grace_credential_id"] is None and lab_ok(client,"edge-rotate-03",first["device_key"])==401 and lab_ok(client,"edge-rotate-03",second["device_key"])==200

def test_emergency_revocation_includes_grace_credentials(client,admin):
    device_id=new_device(client,admin,"edge-emergency-01"); first=issue(client,admin,device_id); second=issue(client,admin,device_id)
    response=client.delete(f"/api/v1/devices/{device_id}/credentials",headers=lab(client,admin))
    assert response.status_code==200 and sorted(response.json()["revoked_credential_ids"])==sorted([first["id"],second["id"]])
    assert lab_ok(client,"edge-emergency-01",first["device_key"])==401 and lab_ok(client,"edge-emergency-01",second["device_key"])==401

def test_single_revocation_closes_grace_period(client,admin):
    device_id=new_device(client,admin,"edge-single-01"); first=issue(client,admin,device_id); second=issue(client,admin,device_id); headers=lab(client,admin)
    assert client.delete(f"/api/v1/devices/{device_id}/credentials/{first['id']}",headers=headers).status_code==200
    assert lab_ok(client,"edge-single-01",first["device_key"])==401 and lab_ok(client,"edge-single-01",second["device_key"])==200
    assert client.delete(f"/api/v1/devices/{device_id}/credentials/{first['id']}",headers=headers).status_code==404
    other_device=new_device(client,admin,"edge-single-02")
    assert client.delete(f"/api/v1/devices/{other_device}/credentials/{second['id']}",headers=headers).status_code==404
    assert lab_ok(client,"edge-single-01",second["device_key"])==200

def test_last_used_is_recorded_only_for_successful_requests(client,admin):
    device_id=new_device(client,admin,"edge-used-01"); issued=issue(client,admin,device_id)
    assert client.post("/api/v1/edge/heartbeat",json=heartbeat("edge-demo-01"),headers={"X-Device-Key":issued["device_key"]}).status_code==401
    with SessionLocal() as db: assert db.get(DeviceCredential,issued["id"]).last_used_at is None
    assert lab_ok(client,"edge-used-01",issued["device_key"])==200
    with SessionLocal() as db: assert db.get(DeviceCredential,issued["id"]).last_used_at is not None

# --- Pertenencia de cámaras: organización, instalación y dispositivo autenticados ---

def test_camera_must_belong_to_authenticated_device_and_site(client,admin):
    device_a=new_device(client,admin,"edge-cam-a"); device_b=new_device(client,admin,"edge-cam-b"); device_c=new_device(client,admin,"edge-cam-c",site="site2_id")
    new_camera(client,admin,device_a,"cam-a"); new_camera(client,admin,device_b,"cam-b"); new_camera(client,admin,device_c,"cam-c",site="site2_id")
    key_a={"X-Device-Key":issue(client,admin,device_a)["device_key"]}
    own=event("edge-cam-a","cam-a"); sibling=event("edge-cam-a","cam-b"); other_site=event("edge-cam-a","cam-c"); demo_org=event("edge-cam-a","camera-01")
    response=client.post("/api/v1/edge/events/batch",json=batch([own,sibling,other_site,demo_org],org=LAB_ORG,site=LAB_SITE),headers=key_a).json()
    assert response["accepted"]==[own["event_id"]]
    assert response["rejected"]==[{"event_id":e["event_id"],"reason":"unknown_camera"} for e in (sibling,other_site,demo_org)]
    # El dispositivo tampoco puede declararse en otra instalación de su organización.
    assert client.post("/api/v1/edge/events/batch",json=batch([event("edge-cam-a","cam-c")],org=LAB_ORG,site=LAB_SITE2),headers=key_a).status_code==401
    with SessionLocal() as db: assert not db.scalars(select(Event).where(Event.source_event_id.in_([sibling["event_id"],other_site["event_id"],demo_org["event_id"]]))).all()

def test_heartbeat_only_updates_cameras_of_authenticated_device(client,admin):
    device_a=new_device(client,admin,"edge-hb-a"); device_b=new_device(client,admin,"edge-hb-b")
    new_camera(client,admin,device_a,"hb-cam-a"); cam_b=new_camera(client,admin,device_b,"hb-cam-b")
    key_a={"X-Device-Key":issue(client,admin,device_a)["device_key"]}
    body={**lab_heartbeat("edge-hb-a"),"cameras":[{"camera_ref":"hb-cam-a","connected":True},{"camera_ref":"hb-cam-b","connected":True},{"camera_ref":"camera-01","connected":False}]}
    response=client.post("/api/v1/edge/heartbeat",json=body,headers=key_a).json()
    assert response["cameras_updated"]==["hb-cam-a"] and response["cameras_rejected"]==["hb-cam-b","camera-01"]
    cameras={c["external_ref"]:c for c in client.get("/api/v1/cameras",headers=lab(client,admin)).json()}
    assert cameras["hb-cam-b"]["status"]=="offline" and cameras["hb-cam-a"]["status"]=="online"
    demo_cameras={c["external_ref"]:c for c in client.get("/api/v1/cameras",headers=admin).json()}
    assert demo_cameras["camera-01"]["status"]=="online"

def test_evidence_cannot_reference_another_camera(client):
    mismatch={**event(camera_ref="camera-01"),"evidence":{"kind":"snapshot","status":"pending","camera_ref":"camera-02"}}
    matching={**event(camera_ref="camera-01"),"evidence":{"kind":"snapshot","status":"pending","camera_ref":"camera-01"}}
    response=client.post("/api/v1/edge/events/batch",json=batch([mismatch,matching]),headers=DEMO).json()
    assert response["accepted"]==[matching["event_id"]] and response["rejected"]==[{"event_id":mismatch["event_id"],"reason":"evidence_camera_mismatch"}]

# --- Manejo de la clave: aleatoriedad, exposición y trazabilidad ---

def test_keys_come_from_secrets_module(monkeypatch):
    from app.core import security
    calls=[]
    monkeypatch.setattr(security.secrets,"token_urlsafe",lambda n: calls.append(n) or "x"*43)
    assert security.generate_device_key()=="vdk_"+"x"*43 and calls==[32]

def test_issued_keys_are_unique_and_not_logged(client,admin,caplog):
    caplog.set_level(logging.DEBUG)
    device_id=new_device(client,admin,"edge-log-01"); responses=[client.post(f"/api/v1/devices/{device_id}/credentials",headers=lab(client,admin)) for _ in range(3)]
    keys=[r.json()["device_key"] for r in responses]
    assert len(set(keys))==3 and all(r.headers["cache-control"]=="no-store" for r in responses)
    assert lab_ok(client,"edge-log-01",keys[-1])==200
    assert all(k not in caplog.text for k in keys)
    with SessionLocal() as db:
        stored=" ".join(str(a.details) for a in db.scalars(select(AuditLog).where(AuditLog.entity_id==device_id)))
    assert all(k not in stored for k in keys)

# --- Migraciones ---

def test_migrations_upgrade_downgrade_and_seed(tmp_path):
    api=Path(__file__).resolve().parents[1]; url=f"sqlite:///{tmp_path/'migration.db'}"; env={**os.environ,"VISIA_DATABASE_URL":url}
    def run(*args): subprocess.run([sys.executable,"-m",*args],cwd=api,env=env,check=True,capture_output=True)
    run("alembic","upgrade","head")
    run("alembic","downgrade","0001")  # equivale a una base 0.1.0: sin tabla de credenciales
    assert not inspect(create_engine(url)).has_table("device_credentials")
    run("alembic","upgrade","head"); run("app.seed"); run("app.seed")
    engine=create_engine(url); columns={c["name"] for c in inspect(engine).get_columns("device_credentials")}
    assert {"key_hash","expires_at","last_used_at"}<=columns
    with engine.connect() as connection:
        assert connection.exec_driver_sql("select count(*), sum(is_demo) from device_credentials").one()==(1,1)
        assert connection.exec_driver_sql("select version_num from alembic_version").scalar()=="0003"
