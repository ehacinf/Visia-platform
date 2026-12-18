import enum
import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

def uid() -> str: return str(uuid.uuid4())
def now() -> datetime: return datetime.now(timezone.utc)

class UserStatus(str, enum.Enum): ACTIVE="active"; SUSPENDED="suspended"
class HealthStatus(str, enum.Enum): ONLINE="online"; OFFLINE="offline"; DEGRADED="degraded"; STALE="stale"
class IncidentStatus(str, enum.Enum): OPEN="open"; ACKNOWLEDGED="acknowledged"; CONFIRMED="confirmed"; FALSE_ALARM="false_alarm"; CLOSED="closed"

class Organization(Base):
    __tablename__="organizations"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str]=mapped_column(String(160)); slug: Mapped[str]=mapped_column(String(80), unique=True)
    external_ref: Mapped[Optional[str]]=mapped_column(String(160), nullable=True)
    active: Mapped[bool]=mapped_column(Boolean, default=True); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)

class Site(Base):
    __tablename__="sites"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str]=mapped_column(String(160)); code: Mapped[str]=mapped_column(String(80)); timezone: Mapped[str]=mapped_column(String(80), default="America/Santiago")
    active: Mapped[bool]=mapped_column(Boolean, default=True)
    __table_args__=(UniqueConstraint("organization_id","code"),)

class User(Base):
    __tablename__="users"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str]=mapped_column(String(255), unique=True, index=True); full_name: Mapped[str]=mapped_column(String(160))
    password_hash: Mapped[str]=mapped_column(String(255)); status: Mapped[UserStatus]=mapped_column(Enum(UserStatus), default=UserStatus.ACTIVE)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)

class Membership(Base):
    __tablename__="memberships"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str]=mapped_column(ForeignKey("users.id"), index=True); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    role: Mapped[str]=mapped_column(String(60)); permissions: Mapped[list]=mapped_column(JSON, default=list); site_ids: Mapped[list]=mapped_column(JSON, default=list)
    __table_args__=(UniqueConstraint("user_id","organization_id"),)

class ModuleRegistration(Base):
    __tablename__="modules"
    id: Mapped[str]=mapped_column(String(80), primary_key=True); name: Mapped[str]=mapped_column(String(120)); description: Mapped[str]=mapped_column(Text)
    version: Mapped[str]=mapped_column(String(30)); status: Mapped[str]=mapped_column(String(30), default="available")
    manifest: Mapped[dict]=mapped_column(JSON, default=dict)

class ModuleEnablement(Base):
    __tablename__="module_enablements"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    site_id: Mapped[Optional[str]]=mapped_column(ForeignKey("sites.id"), nullable=True); module_id: Mapped[str]=mapped_column(ForeignKey("modules.id")); enabled: Mapped[bool]=mapped_column(Boolean, default=True)
    __table_args__=(UniqueConstraint("organization_id","site_id","module_id"),)

class Device(Base):
    __tablename__="devices"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    site_id: Mapped[str]=mapped_column(ForeignKey("sites.id"), index=True); name: Mapped[str]=mapped_column(String(160)); external_ref: Mapped[str]=mapped_column(String(160))
    status: Mapped[HealthStatus]=mapped_column(Enum(HealthStatus), default=HealthStatus.OFFLINE); last_seen_at: Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True), nullable=True)
    cpu_percent: Mapped[Optional[float]]=mapped_column(Float, nullable=True); memory_percent: Mapped[Optional[float]]=mapped_column(Float, nullable=True); temperature_c: Mapped[Optional[float]]=mapped_column(Float, nullable=True); storage_percent: Mapped[Optional[float]]=mapped_column(Float, nullable=True)
    capabilities: Mapped[dict]=mapped_column(JSON, default=dict); errors: Mapped[list]=mapped_column(JSON, default=list); pending_sync: Mapped[int]=mapped_column(Integer, default=0); config_version: Mapped[str]=mapped_column(String(40), default="1")
    __table_args__=(UniqueConstraint("organization_id","external_ref"),)

class DeviceCredential(Base):
    """Credencial de un dispositivo Edge. Sólo se guarda el hash SHA-256 de la clave; la clave en claro se muestra una única vez al emitirla."""
    __tablename__="device_credentials"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    device_id: Mapped[str]=mapped_column(ForeignKey("devices.id"), index=True); key_hash: Mapped[str]=mapped_column(String(64), unique=True, index=True); key_hint: Mapped[str]=mapped_column(String(12))
    is_demo: Mapped[bool]=mapped_column(Boolean, default=False); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now); created_by: Mapped[Optional[str]]=mapped_column(ForeignKey("users.id"), nullable=True)
    revoked_at: Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True), nullable=True); revoked_by: Mapped[Optional[str]]=mapped_column(ForeignKey("users.id"), nullable=True)
    expires_at: Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True), nullable=True); last_used_at: Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True), nullable=True)

class Camera(Base):
    __tablename__="cameras"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True)
    site_id: Mapped[str]=mapped_column(ForeignKey("sites.id")); device_id: Mapped[str]=mapped_column(ForeignKey("devices.id")); name: Mapped[str]=mapped_column(String(160)); external_ref: Mapped[str]=mapped_column(String(160)); area: Mapped[str]=mapped_column(String(160))
    status: Mapped[HealthStatus]=mapped_column(Enum(HealthStatus), default=HealthStatus.OFFLINE); analysis_status: Mapped[str]=mapped_column(String(40), default="stopped"); last_frame_at: Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__=(UniqueConstraint("organization_id","external_ref"),)

class Event(Base):
    __tablename__="events"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True); site_id: Mapped[str]=mapped_column(ForeignKey("sites.id"), index=True)
    device_id: Mapped[str]=mapped_column(ForeignKey("devices.id")); camera_id: Mapped[Optional[str]]=mapped_column(ForeignKey("cameras.id"), nullable=True)
    source_event_id: Mapped[str]=mapped_column(String(160)); event_type: Mapped[str]=mapped_column(String(80), index=True); severity: Mapped[str]=mapped_column(String(30), default="medium")
    occurred_at: Mapped[datetime]=mapped_column(DateTime(timezone=True)); received_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now); original_payload: Mapped[dict]=mapped_column(JSON)
    __table_args__=(UniqueConstraint("organization_id","source_event_id"),)

class Incident(Base):
    __tablename__="incidents"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True); site_id: Mapped[str]=mapped_column(ForeignKey("sites.id"), index=True); event_id: Mapped[str]=mapped_column(ForeignKey("events.id"), unique=True)
    title: Mapped[str]=mapped_column(String(220)); severity: Mapped[str]=mapped_column(String(30)); status: Mapped[IncidentStatus]=mapped_column(Enum(IncidentStatus), default=IncidentStatus.OPEN); assigned_to: Mapped[Optional[str]]=mapped_column(ForeignKey("users.id"), nullable=True); verdict: Mapped[Optional[str]]=mapped_column(Text, nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now); updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now, onupdate=now)

class IncidentComment(Base):
    __tablename__="incident_comments"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); incident_id: Mapped[str]=mapped_column(ForeignKey("incidents.id"), index=True); user_id: Mapped[str]=mapped_column(ForeignKey("users.id")); body: Mapped[str]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)

class Evidence(Base):
    __tablename__="evidence"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True); event_id: Mapped[str]=mapped_column(ForeignKey("events.id")); kind: Mapped[str]=mapped_column(String(40)); status: Mapped[str]=mapped_column(String(40)); storage_ref: Mapped[Optional[str]]=mapped_column(String(500), nullable=True); metadata_json: Mapped[dict]=mapped_column(JSON, default=dict)

class Notification(Base):
    __tablename__="notifications"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[str]=mapped_column(ForeignKey("organizations.id"), index=True); user_id: Mapped[str]=mapped_column(ForeignKey("users.id"), index=True); site_id: Mapped[Optional[str]]=mapped_column(ForeignKey("sites.id"), nullable=True); incident_id: Mapped[Optional[str]]=mapped_column(ForeignKey("incidents.id"), nullable=True)
    title: Mapped[str]=mapped_column(String(220)); category: Mapped[str]=mapped_column(String(80)); severity: Mapped[str]=mapped_column(String(30)); read: Mapped[bool]=mapped_column(Boolean, default=False); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)

class AuditLog(Base):
    __tablename__="audit_logs"
    id: Mapped[str]=mapped_column(String(36), primary_key=True, default=uid); organization_id: Mapped[Optional[str]]=mapped_column(ForeignKey("organizations.id"), nullable=True, index=True); user_id: Mapped[Optional[str]]=mapped_column(ForeignKey("users.id"), nullable=True); action: Mapped[str]=mapped_column(String(120)); entity_type: Mapped[str]=mapped_column(String(80)); entity_id: Mapped[Optional[str]]=mapped_column(String(80), nullable=True); details: Mapped[dict]=mapped_column(JSON, default=dict); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), default=now)

