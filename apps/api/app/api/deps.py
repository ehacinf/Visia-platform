from typing import Optional
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.security import decode_token
from app.db.session import get_db
from app.domain.models import Membership, User, UserStatus

bearer=HTTPBearer(auto_error=False)

def current_user(credentials: Optional[HTTPAuthorizationCredentials]=Depends(bearer), db:Session=Depends(get_db)) -> User:
    if not credentials: raise HTTPException(401,"Sesión requerida")
    try: user_id=decode_token(credentials.credentials)
    except Exception: raise HTTPException(401,"Sesión inválida o vencida")
    user=db.get(User,user_id)
    if not user or user.status != UserStatus.ACTIVE: raise HTTPException(401,"Usuario no disponible")
    return user

def org_membership(x_organization_id:str=Header(...), user:User=Depends(current_user), db:Session=Depends(get_db)) -> Membership:
    membership=db.scalar(select(Membership).where(Membership.user_id==user.id,Membership.organization_id==x_organization_id))
    if not membership: raise HTTPException(403,"Sin acceso a la organización")
    return membership

def require(permission:str):
    def dependency(membership:Membership=Depends(org_membership)) -> Membership:
        if "*" not in membership.permissions and permission not in membership.permissions: raise HTTPException(403,"Permiso insuficiente")
        return membership
    return dependency

def ensure_site(membership:Membership, site_id:str):
    if membership.site_ids and site_id not in membership.site_ids: raise HTTPException(403,"Sin acceso a la instalación")

