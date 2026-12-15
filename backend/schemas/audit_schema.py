from datetime import datetime
from typing import Optional
 
from pydantic import BaseModel, ConfigDict
 
 
class AuditListItemResponse(BaseModel):
    created_at: datetime
    actor: str
    actor_role: str
    action: str
 
 
class AuditLogResponse(BaseModel):
    audit_id: int
    actor_user_id: Optional[int] = None
    actor_role: str
    action: str
    module: str
    record_type: str
    record_id: Optional[int] = None
    description: str
    previous_data: Optional[str] = None
    new_data: Optional[str] = None
    reason: Optional[str] = None
    created_at: datetime
 
    model_config = ConfigDict(from_attributes=True)
 
 
class AuditSummaryResponse(BaseModel):
    total_actions: int
    system_actions: int
    administrator_actions: int
    librarian_actions: int
    member_actions: int
