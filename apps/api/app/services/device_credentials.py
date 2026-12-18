"""Reglas de vida de las credenciales de dispositivo (PLT-03): rotación con periodo de gracia y revocación inmediata."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import device_key_hint, generate_device_key, hash_device_key
from app.domain.models import Device, DeviceCredential

NEVER = datetime.min.replace(tzinfo=timezone.utc)

def utc(value: Optional[datetime]) -> Optional[datetime]:
    # SQLite devuelve fechas sin zona; todas se guardan en UTC.
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value

def state(c: DeviceCredential, at: Optional[datetime] = None) -> str:
    at = at or datetime.now(timezone.utc)
    if c.revoked_at: return "revoked"
    if c.expires_at and utc(c.expires_at) <= at: return "expired"
    return "grace" if c.expires_at else "active"

def usable(c: DeviceCredential, at: Optional[datetime] = None) -> bool:
    return state(c, at) in {"active", "grace"}

def usable_credentials(db: Session, device: Device, at: datetime) -> list[DeviceCredential]:
    rows = db.scalars(select(DeviceCredential).where(DeviceCredential.organization_id == device.organization_id, DeviceCredential.device_id == device.id, DeviceCredential.revoked_at.is_(None))).all()
    return sorted((c for c in rows if usable(c, at)), key=lambda c: utc(c.created_at), reverse=True)

def rotate(db: Session, device: Device, actor_id: str) -> tuple[DeviceCredential, str, dict]:
    """Emite una clave nueva. Queda en gracia (hasta now+gracia) la credencial utilizable que el equipo usó por última vez
    o, si ninguna se ha usado, la más reciente; cualquier otra se revoca ya: nunca hay más de dos credenciales utilizables.
    Así, si una clave emitida se pierde antes de instalarse y se emite otra, no se revoca la que el equipo usa realmente."""
    now = datetime.now(timezone.utc); grace_hours = settings.device_credential_grace_hours
    current = usable_credentials(db, device, now)
    keep = max(current, key=lambda c: (utc(c.last_used_at) or NEVER, utc(c.created_at))) if current and grace_hours > 0 else None
    revoked = []
    for c in current:
        if c is keep:
            limit = now + timedelta(hours=grace_hours)
            c.expires_at = min(utc(c.expires_at), limit) if c.expires_at else limit
        else:
            c.revoked_at = now; c.revoked_by = actor_id; revoked.append(c.id)
    key = generate_device_key()
    credential = DeviceCredential(organization_id=device.organization_id, device_id=device.id, key_hash=hash_device_key(key), key_hint=device_key_hint(key), is_demo=False, created_by=actor_id, created_at=now)
    db.add(credential); db.flush()
    details = {"credential_id": credential.id, "key_hint": credential.key_hint, "grace_hours": grace_hours, "grace_credential_id": keep.id if keep else None, "grace_expires_at": utc(keep.expires_at).isoformat() if keep else None, "revoked_credential_ids": revoked}
    return credential, key, details

def revoke(db: Session, device: Device, actor_id: str, credential_id: Optional[str] = None) -> list[str]:
    """Revocación de emergencia: inmediata, incluye credenciales en gracia. Con credential_id revoca sólo esa."""
    query = select(DeviceCredential).where(DeviceCredential.organization_id == device.organization_id, DeviceCredential.device_id == device.id, DeviceCredential.revoked_at.is_(None))
    if credential_id: query = query.where(DeviceCredential.id == credential_id)
    now = datetime.now(timezone.utc); rows = db.scalars(query).all()
    for c in rows: c.revoked_at = now; c.revoked_by = actor_id
    return [c.id for c in rows]
