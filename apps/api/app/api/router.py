from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import current_user, ensure_site, org_membership, require
from app.api.schemas import *
from app.core.security import create_token, hash_password, verify_password
from app.db.session import get_db
from app.domain.models import *
from app.services import device_credentials as credentials
from app.services.audit import record

router=APIRouter()

@router.post("/auth/login",response_model=TokenOutput)
def login(data:LoginInput,db:Session=Depends(get_db)):
    user=db.scalar(select(User).where(func.lower(User.email)==data.email.lower()))
    if not user or not verify_password(data.password,user.password_hash) or user.status != UserStatus.ACTIVE: raise HTTPException(401,"Credenciales inválidas")
    record(db,"auth.login","user",user.id,user_id=user.id); db.commit()
    return TokenOutput(access_token=create_token(user.id))

@router.get("/auth/me")
def me(user:User=Depends(current_user),db:Session=Depends(get_db)):
    memberships=db.scalars(select(Membership).where(Membership.user_id==user.id)).all()
    orgs={o.id:o for o in db.scalars(select(Organization).where(Organization.id.in_([m.organization_id for m in memberships]))).all()}
    return {"id":user.id,"email":user.email,"full_name":user.full_name,"memberships":[{"organization":OrganizationOut.model_validate(orgs[m.organization_id]),"role":m.role,"permissions":m.permissions,"site_ids":m.site_ids} for m in memberships]}

@router.get("/organizations")
def organizations(user:User=Depends(current_user),db:Session=Depends(get_db)):
    ids=db.scalars(select(Membership.organization_id).where(Membership.user_id==user.id)).all()
    return db.scalars(select(Organization).where(Organization.id.in_(ids)).order_by(Organization.name)).all()

@router.post("/organizations")
def create_org(data:OrgCreate,user:User=Depends(current_user),db:Session=Depends(get_db)):
    if user.email != "admin@demo.visia": raise HTTPException(403,"Sólo administración interna puede crear organizaciones")
    org=Organization(name=data.name,slug=data.slug); db.add(org); db.flush(); db.add(Membership(user_id=user.id,organization_id=org.id,role="internal_admin",permissions=["*"],site_ids=[])); record(db,"organization.create","organization",org.id,org.id,user.id); db.commit(); return org

@router.get("/sites")
def sites(m:Membership=Depends(org_membership),db:Session=Depends(get_db)):
    query=select(Site).where(Site.organization_id==m.organization_id)
    if m.site_ids: query=query.where(Site.id.in_(m.site_ids))
    return db.scalars(query.order_by(Site.name)).all()

@router.post("/sites")
def create_site(data:SiteCreate,m:Membership=Depends(require("sites.manage")),user:User=Depends(current_user),db:Session=Depends(get_db)):
    site=Site(organization_id=m.organization_id,**data.model_dump()); db.add(site); db.flush(); record(db,"site.create","site",site.id,m.organization_id,user.id); db.commit(); return site

@router.get("/users")
def users(m:Membership=Depends(require("users.view")),db:Session=Depends(get_db)):
    rows=db.execute(select(User,Membership).join(Membership,Membership.user_id==User.id).where(Membership.organization_id==m.organization_id)).all()
    return [{"id":u.id,"email":u.email,"full_name":u.full_name,"status":u.status,"role":mem.role,"permissions":mem.permissions} for u,mem in rows]

@router.post("/users")
def create_user(data:UserCreate,m:Membership=Depends(require("users.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    if db.scalar(select(User).where(func.lower(User.email)==data.email.lower())): raise HTTPException(409,"El correo ya existe")
    user=User(email=data.email.lower(),full_name=data.full_name,password_hash=hash_password(data.password)); db.add(user); db.flush(); db.add(Membership(user_id=user.id,organization_id=m.organization_id,role=data.role,permissions=data.permissions,site_ids=[])); record(db,"user.create","user",user.id,m.organization_id,actor.id); db.commit(); return {"id":user.id,"email":user.email}

@router.get("/modules")
def modules(m:Membership=Depends(org_membership),db:Session=Depends(get_db)):
    registrations=db.scalars(select(ModuleRegistration).order_by(ModuleRegistration.name)).all(); enabled={e.module_id:e.enabled for e in db.scalars(select(ModuleEnablement).where(ModuleEnablement.organization_id==m.organization_id,ModuleEnablement.site_id.is_(None))).all()}
    return [{"id":x.id,"name":x.name,"description":x.description,"version":x.version,"status":x.status,"manifest":x.manifest,"enabled":enabled.get(x.id,False)} for x in registrations]

@router.put("/modules/{module_id}")
def toggle_module(module_id:str,data:ModuleToggle,m:Membership=Depends(require("modules.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    if not db.get(ModuleRegistration,module_id): raise HTTPException(404,"Módulo inexistente")
    item=db.scalar(select(ModuleEnablement).where(ModuleEnablement.organization_id==m.organization_id,ModuleEnablement.site_id.is_(None),ModuleEnablement.module_id==module_id))
    if item: item.enabled=data.enabled
    else: db.add(ModuleEnablement(organization_id=m.organization_id,module_id=module_id,enabled=data.enabled))
    record(db,"module.toggle","module",module_id,m.organization_id,actor.id,{"enabled":data.enabled}); db.commit(); return {"ok":True}

@router.get("/devices")
def devices(site_id:Optional[str]=None,m:Membership=Depends(require("devices.view")),db:Session=Depends(get_db)):
    q=select(Device).where(Device.organization_id==m.organization_id); q=q.where(Device.site_id==site_id) if site_id else q
    if site_id: ensure_site(m,site_id)
    return db.scalars(q.order_by(Device.name)).all()

@router.post("/devices")
def create_device(data:DeviceCreate,m:Membership=Depends(require("devices.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    ensure_site(m,data.site_id); device=Device(organization_id=m.organization_id,**data.model_dump()); db.add(device); db.flush(); record(db,"device.create","device",device.id,m.organization_id,actor.id); db.commit(); return device

def managed_device(device_id:str,m:Membership,db:Session,lock:bool=False) -> Device:
    query=select(Device).where(Device.id==device_id,Device.organization_id==m.organization_id)
    device=db.scalar(query.with_for_update() if lock else query)
    if not device: raise HTTPException(404,"Dispositivo inexistente")
    ensure_site(m,device.site_id); return device

def credential_out(c:DeviceCredential) -> dict:
    # Nunca incluye la clave ni su hash.
    return {"id":c.id,"device_id":c.device_id,"key_hint":c.key_hint,"is_demo":c.is_demo,"state":credentials.state(c),"active":credentials.usable(c),"created_at":c.created_at,"created_by":c.created_by,"expires_at":c.expires_at,"last_used_at":c.last_used_at,"revoked_at":c.revoked_at,"revoked_by":c.revoked_by}

@router.get("/devices/{device_id}/credentials")
def device_credentials(device_id:str,m:Membership=Depends(require("devices.manage")),db:Session=Depends(get_db)):
    device=managed_device(device_id,m,db)
    return [credential_out(c) for c in db.scalars(select(DeviceCredential).where(DeviceCredential.organization_id==m.organization_id,DeviceCredential.device_id==device.id).order_by(DeviceCredential.created_at.desc())).all()]

@router.post("/devices/{device_id}/credentials")
def issue_device_credential(device_id:str,response:Response,m:Membership=Depends(require("devices.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    """Emisión o rotación programada: la credencial vigente sigue válida durante el periodo de gracia. La clave en claro sólo aparece en esta respuesta."""
    device=managed_device(device_id,m,db,lock=True); credential,key,details=credentials.rotate(db,device,actor.id)
    record(db,"device.credential.rotate" if details["grace_credential_id"] or details["revoked_credential_ids"] else "device.credential.issue","device",device.id,m.organization_id,actor.id,details)
    db.commit(); response.headers["Cache-Control"]="no-store"; response.headers["Pragma"]="no-cache"
    return {**credential_out(credential),"device_key":key,"grace_credential_id":details["grace_credential_id"],"grace_expires_at":details["grace_expires_at"]}

@router.delete("/devices/{device_id}/credentials")
def revoke_device_credentials(device_id:str,m:Membership=Depends(require("devices.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    """Revocación de emergencia: invalida de inmediato todas las credenciales del dispositivo, incluidas las que están en gracia."""
    device=managed_device(device_id,m,db,lock=True); revoked=credentials.revoke(db,device,actor.id)
    record(db,"device.credential.revoke","device",device.id,m.organization_id,actor.id,{"scope":"all","revoked_credential_ids":revoked}); db.commit()
    return {"revoked":len(revoked),"revoked_credential_ids":revoked}

@router.delete("/devices/{device_id}/credentials/{credential_id}")
def revoke_device_credential(device_id:str,credential_id:str,m:Membership=Depends(require("devices.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    """Revoca una sola credencial; sirve para cerrar el periodo de gracia en cuanto el equipo usa la clave nueva."""
    device=managed_device(device_id,m,db,lock=True); revoked=credentials.revoke(db,device,actor.id,credential_id)
    if not revoked: raise HTTPException(404,"Credencial inexistente o ya revocada")
    record(db,"device.credential.revoke","device",device.id,m.organization_id,actor.id,{"scope":"single","revoked_credential_ids":revoked}); db.commit()
    return {"revoked":1,"revoked_credential_ids":revoked}

@router.get("/cameras")
def cameras(site_id:Optional[str]=None,m:Membership=Depends(require("devices.view")),db:Session=Depends(get_db)):
    q=select(Camera).where(Camera.organization_id==m.organization_id); q=q.where(Camera.site_id==site_id) if site_id else q
    if site_id: ensure_site(m,site_id)
    return db.scalars(q.order_by(Camera.name)).all()

@router.post("/cameras")
def create_camera(data:CameraCreate,m:Membership=Depends(require("devices.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    ensure_site(m,data.site_id); device=db.get(Device,data.device_id)
    if not device or device.organization_id!=m.organization_id: raise HTTPException(404,"Dispositivo inexistente")
    camera=Camera(organization_id=m.organization_id,**data.model_dump()); db.add(camera); db.flush(); record(db,"camera.create","camera",camera.id,m.organization_id,actor.id); db.commit(); return camera

@router.get("/events")
def events(site_id:Optional[str]=None,event_type:Optional[str]=None,m:Membership=Depends(require("events.view")),db:Session=Depends(get_db)):
    q=select(Event).where(Event.organization_id==m.organization_id)
    if site_id: ensure_site(m,site_id); q=q.where(Event.site_id==site_id)
    if event_type: q=q.where(Event.event_type==event_type)
    return db.scalars(q.order_by(Event.occurred_at.desc()).limit(200)).all()

@router.get("/incidents")
def incidents(site_id:Optional[str]=None,status:Optional[str]=None,m:Membership=Depends(require("incidents.view")),db:Session=Depends(get_db)):
    q=select(Incident).where(Incident.organization_id==m.organization_id)
    if site_id: ensure_site(m,site_id); q=q.where(Incident.site_id==site_id)
    if status: q=q.where(Incident.status==status)
    return db.scalars(q.order_by(Incident.created_at.desc()).limit(200)).all()

@router.get("/incidents/{incident_id}")
def incident_detail(incident_id:str,m:Membership=Depends(require("incidents.view")),db:Session=Depends(get_db)):
    incident=db.scalar(select(Incident).where(Incident.id==incident_id,Incident.organization_id==m.organization_id))
    if not incident: raise HTTPException(404,"Incidente inexistente")
    event=db.get(Event,incident.event_id); evidence=db.scalars(select(Evidence).where(Evidence.event_id==event.id,Evidence.organization_id==m.organization_id)).all(); comments=db.scalars(select(IncidentComment).where(IncidentComment.incident_id==incident.id).order_by(IncidentComment.created_at)).all()
    return {"incident":incident,"event":event,"evidence":evidence,"comments":comments}

@router.patch("/incidents/{incident_id}")
def update_incident(incident_id:str,data:IncidentUpdate,m:Membership=Depends(require("incidents.manage")),actor:User=Depends(current_user),db:Session=Depends(get_db)):
    incident=db.scalar(select(Incident).where(Incident.id==incident_id,Incident.organization_id==m.organization_id))
    if not incident: raise HTTPException(404,"Incidente inexistente")
    try: incident.status=IncidentStatus(data.status)
    except ValueError: raise HTTPException(422,"Estado inválido")
    incident.verdict=data.verdict or incident.verdict; incident.assigned_to=data.assigned_to or incident.assigned_to; incident.updated_at=datetime.now(timezone.utc)
    if data.comment: db.add(IncidentComment(incident_id=incident.id,user_id=actor.id,body=data.comment))
    record(db,"incident.update","incident",incident.id,m.organization_id,actor.id,{"status":data.status}); db.commit(); return incident

@router.get("/notifications")
def notifications(unread_only:bool=False,m:Membership=Depends(org_membership),user:User=Depends(current_user),db:Session=Depends(get_db)):
    q=select(Notification).where(Notification.organization_id==m.organization_id,Notification.user_id==user.id)
    if unread_only: q=q.where(Notification.read.is_(False))
    return db.scalars(q.order_by(Notification.created_at.desc()).limit(100)).all()

@router.patch("/notifications/{notification_id}/read")
def read_notification(notification_id:str,m:Membership=Depends(org_membership),user:User=Depends(current_user),db:Session=Depends(get_db)):
    item=db.scalar(select(Notification).where(Notification.id==notification_id,Notification.organization_id==m.organization_id,Notification.user_id==user.id))
    if not item: raise HTTPException(404,"Notificación inexistente")
    item.read=True; db.commit(); return {"ok":True}

@router.get("/dashboard")
def dashboard(site_id:Optional[str]=None,m:Membership=Depends(org_membership),db:Session=Depends(get_db)):
    if site_id: ensure_site(m,site_id)
    def scoped(model):
        q=select(func.count()).select_from(model).where(model.organization_id==m.organization_id)
        return q.where(model.site_id==site_id) if site_id and hasattr(model,"site_id") else q
    device_total=db.scalar(scoped(Device)) or 0; device_online=db.scalar(scoped(Device).where(Device.status==HealthStatus.ONLINE)) or 0; camera_total=db.scalar(scoped(Camera)) or 0; camera_online=db.scalar(scoped(Camera).where(Camera.status==HealthStatus.ONLINE)) or 0
    incident_q=scoped(Incident).where(Incident.status.not_in([IncidentStatus.CLOSED,IncidentStatus.FALSE_ALARM])); open_incidents=db.scalar(incident_q) or 0
    pending_sync=db.scalar(select(func.coalesce(func.sum(Device.pending_sync),0)).where(Device.organization_id==m.organization_id)) or 0
    recent=db.scalars(select(Incident).where(Incident.organization_id==m.organization_id).order_by(Incident.created_at.desc()).limit(5)).all()
    return {"devices":{"online":device_online,"total":device_total},"cameras":{"online":camera_online,"total":camera_total},"open_incidents":open_incidents,"pending_sync":pending_sync,"recent_incidents":recent}

@router.get("/audit")
def audit(m:Membership=Depends(require("audit.view")),db:Session=Depends(get_db)):
    return db.scalars(select(AuditLog).where(AuditLog.organization_id==m.organization_id).order_by(AuditLog.created_at.desc()).limit(200)).all()

