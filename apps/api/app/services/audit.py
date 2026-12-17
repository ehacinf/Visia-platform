from sqlalchemy.orm import Session
from app.domain.models import AuditLog

def record(db:Session, action:str, entity_type:str, entity_id=None, organization_id=None, user_id=None, details=None):
    db.add(AuditLog(action=action,entity_type=entity_type,entity_id=entity_id,organization_id=organization_id,user_id=user_id,details=details or {}))

