from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class ORMModel(BaseModel): model_config=ConfigDict(from_attributes=True, use_enum_values=True)
class LoginInput(BaseModel): email: EmailStr; password: str=Field(min_length=8)
class TokenOutput(BaseModel): access_token: str; token_type: str="bearer"
class OrganizationOut(ORMModel): id:str; name:str; slug:str; active:bool
class SiteOut(ORMModel): id:str; organization_id:str; name:str; code:str; timezone:str; active:bool
class MembershipOut(ORMModel): organization_id:str; role:str; permissions:list[str]; site_ids:list[str]
class MeOut(ORMModel): id:str; email:str; full_name:str; memberships:list[dict[str,Any]]
class SiteCreate(BaseModel): name:str=Field(min_length=2,max_length=160); code:str=Field(min_length=2,max_length=80); timezone:str="America/Santiago"
class UserCreate(BaseModel): email:EmailStr; full_name:str=Field(min_length=2); password:str=Field(min_length=12); role:str="operator"; permissions:list[str]=[]
class ModuleToggle(BaseModel): enabled:bool
class DeviceCreate(BaseModel): site_id:str; name:str=Field(min_length=2); external_ref:str=Field(min_length=2); capabilities:dict[str,Any]={}
class CameraCreate(BaseModel): site_id:str; device_id:str; name:str; external_ref:str; area:str
class EventIn(BaseModel): event_id:str; event_type:str; occurred_at:datetime; device_ref:str; camera_ref:Optional[str]=None; severity:str="medium"; evidence:Optional[dict[str,Any]]=None; payload:dict[str,Any]={}
class EventBatch(BaseModel): organization_ref:str; site_ref:str; events:list[EventIn]=Field(min_length=1,max_length=200)
class HeartbeatCamera(BaseModel): camera_ref:str; connected:bool; analysis_running:bool=True
class HeartbeatIn(BaseModel): organization_ref:str; site_ref:str; device_ref:str; timestamp:datetime; connected:bool=True; cpu_percent:float=0; memory_percent:float=0; temperature_c:float=0; storage_percent:float=0; pending_sync:int=0; capabilities:dict[str,Any]={}; cameras:list[HeartbeatCamera]=[]
class IncidentUpdate(BaseModel): status:str; verdict:Optional[str]=None; assigned_to:Optional[str]=None; comment:Optional[str]=None
class OrgCreate(BaseModel): name:str=Field(min_length=2,max_length=160); slug:str=Field(pattern=r"^[a-z0-9-]+$")

