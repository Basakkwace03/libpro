from datetime import datetime
from typing import Optional
 
from pydantic import BaseModel, ConfigDict, Field, field_validator
 
 
class TrashActionRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=255)
 
    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
 
 
class TrashRecordResponse(BaseModel):
    trash_id: int
    record_type: str
    record_id: int
    display_name: str
    snapshot: str
    status: str
    deleted_by: Optional[int] = None
    deleted_by_role: str
    deletion_reason: str
    deleted_at: datetime
    restored_by: Optional[int] = None
    restored_at: Optional[datetime] = None
    restoration_reason: Optional[str] = None
    purged_by: Optional[int] = None
    purged_at: Optional[datetime] = None
    purge_reason: Optional[str] = None
 
    model_config = ConfigDict(from_attributes=True)
