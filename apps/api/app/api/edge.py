from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.schemas import EventBatch, HeartbeatIn
from app.core.config import settings
from app.core.security import hash_device_key
from app.db.session import get_db
from app.services.device_credentials import usable
from app.domain.models import Camera, Device, DeviceCredential, Event, Evidence, HealthStatus, Incident, Membership, Notification, Organization, Site

router=APIRouter()
INVALID_CREDENTIAL="Credencial de dispositivo inválida"

@dataclass
class DeviceIdentity:
    organization:Organization
    site:Site
    device:Device
    credential:DeviceCredential

def unauthorized():
    # Respuesta única para clave inexistente, revocada, de otro dispositivo o con referencias ajenas: no revela cuál falló.
    return HTTPException(401,INVALID_CREDENTIAL)

def authenticate_device(x_device_key:str=Header(...),db:Session=Depends(get_db)) -> DeviceIdentity:
    credential=db.scalar(select(DeviceCredential).where(DeviceCredential.key_hash==hash_device_key(x_device_key),DeviceCredential.revoked_at.is_(None)))
    now=datetime.now(timezone.utc)
    if not credential or not usable(credential,now) or (credential.is_demo and settings.env=="production"): raise unauthorized()
    device=db.get(Device,credential.device_id)
    if not device or device.organization_id!=credential.organization_id: raise unauthorized()
    organization=db.get(Organization,device.organization_id); site=db.get(Site,device.site_id)
    if not organization or not organization.active or not site or site.organization_id!=organization.id: raise unauthorized()
    credential.last_used_at=now  # se persiste sólo si la petición termina bien (commit del handler)
    return DeviceIdentity(organization,site,device,credential)

def ensure_identity(identity:DeviceIdentity,org_ref:str,site_ref:str,device_refs:set[str]):
    """Un dispositivo sólo puede enviar a nombre propio: organización, instalación y dispositivo del cuerpo deben ser los de su credencial."""
    if org_ref!=identity.organization.slug or site_ref!=identity.site.code or device_refs!={identity.device.external_ref}: raise unauthorized()

def authorized_camera(db:Session,identity:DeviceIdentity,camera_ref:str) -> Optional[Camera]:
    """Una cámara sólo es válida si pertenece a la organización, la instalación y el dispositivo autenticados."""
    return db.scalar(select(Camera).where(Camera.organization_id==identity.organization.id,Camera.site_id==identity.site.id,Camera.device_id==identity.device.id,Camera.external_ref==camera_ref))

@router.post("/events/batch")
def ingest(data:EventBatch,identity:DeviceIdentity=Depends(authenticate_device),db:Session=Depends(get_db)):
    ensure_identity(identity,data.organization_ref,data.site_ref,{item.device_ref for item in data.events})
    org,site,device=identity.organization,identity.site,identity.device
    accepted=[]; duplicates=[]; rejected=[]
    for item in data.events:
        if db.scalar(select(Event).where(Event.organization_id==org.id,Event.source_event_id==item.event_id)):
            duplicates.append(item.event_id); continue
        camera=None
        if item.camera_ref:
            camera=authorized_camera(db,identity,item.camera_ref)
            if not camera: rejected.append({"event_id":item.event_id,"reason":"unknown_camera"}); continue
        if item.evidence and item.evidence.get("camera_ref") not in (None,item.camera_ref):
            # La evidencia hereda la cámara del evento; no puede declarar otra.
            rejected.append({"event_id":item.event_id,"reason":"evidence_camera_mismatch"}); continue
        payload={"event_id":item.event_id,"type":item.event_type,"occurred_at":item.occurred_at.isoformat(),**item.payload}
        event=Event(organization_id=org.id,site_id=site.id,device_id=device.id,camera_id=camera.id if camera else None,source_event_id=item.event_id,event_type=item.event_type,severity=item.severity,occurred_at=item.occurred_at,original_payload=payload)
        db.add(event); db.flush(); accepted.append(item.event_id)
        if item.evidence:
            db.add(Evidence(organization_id=org.id,event_id=event.id,kind=item.evidence.get("kind","snapshot"),status=item.evidence.get("status","pending"),storage_ref=item.evidence.get("storage_ref"),metadata_json=item.evidence))
        if item.event_type in {"intrusion","dwell","line","device_overtemperature","storage_low"}:
            title={"intrusion":"Intrusión detectada","dwell":"Permanencia prolongada","line":"Cruce de línea","device_overtemperature":"Temperatura elevada","storage_low":"Almacenamiento insuficiente"}.get(item.event_type,item.event_type)
            incident=Incident(organization_id=org.id,site_id=site.id,event_id=event.id,title=title,severity=item.severity); db.add(incident); db.flush()
            member_user_ids=db.scalars(select(Membership.user_id).where(Membership.organization_id==org.id)).all()
            for user_id in member_user_ids: db.add(Notification(organization_id=org.id,user_id=user_id,site_id=site.id,incident_id=incident.id,title=title,category="incident",severity=item.severity))
    db.commit()
    return {"accepted":accepted,"duplicates":duplicates,"rejected":rejected,"accepted_count":len(accepted)}

@router.post("/heartbeat")
def heartbeat(data:HeartbeatIn,identity:DeviceIdentity=Depends(authenticate_device),db:Session=Depends(get_db)):
    ensure_identity(identity,data.organization_ref,data.site_ref,{data.device_ref})
    device=identity.device
    device.status=HealthStatus.ONLINE if data.connected else HealthStatus.OFFLINE; device.last_seen_at=data.timestamp; device.cpu_percent=data.cpu_percent; device.memory_percent=data.memory_percent; device.temperature_c=data.temperature_c; device.storage_percent=data.storage_percent; device.pending_sync=data.pending_sync; device.capabilities=data.capabilities
    updated=[]; rejected=[]
    for item in data.cameras:
        camera=authorized_camera(db,identity,item.camera_ref)
        if not camera: rejected.append(item.camera_ref); continue
        camera.status=HealthStatus.ONLINE if item.connected else HealthStatus.OFFLINE; camera.analysis_status="running" if item.analysis_running else "stopped"; camera.last_frame_at=data.timestamp if item.connected else camera.last_frame_at; updated.append(item.camera_ref)
    db.commit(); return {"status":"accepted","cameras_updated":updated,"cameras_rejected":rejected}
