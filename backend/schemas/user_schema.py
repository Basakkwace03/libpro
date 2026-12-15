from datetime import datetime
from typing import Optional
 
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)
 
 
class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=64)
    role: Optional[str] = None
 
    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be empty.")
        return cleaned
 
    @field_validator("role")
    @classmethod
    def validate_role(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        role = value.upper()
        if role not in {"MEMBER", "LIBRARIAN"}:
            raise ValueError("Role can only be MEMBER or LIBRARIAN.")
        return role
 
    @model_validator(mode="after")
    def require_at_least_one_change(self):
        if not any(
            value is not None
            for value in (self.full_name, self.email, self.password, self.role)
        ):
            raise ValueError("Provide at least one field to update.")
        return self
 
 
class UserStatusChange(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=255)
 
    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
 
 
class UserResponse(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    status_changed_at: Optional[datetime] = None
    status_changed_by: Optional[int] = None
    last_login_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    automatically_deactivated: bool = False
    deactivation_reason: Optional[str] = None
 
    model_config = ConfigDict(from_attributes=True)
 
 
class UserStatusLogResponse(BaseModel):
    log_id: int
    target_user_id: int
    performed_by: Optional[int] = None
    action: str
    reason: Optional[str] = None
    created_at: datetime
 
    model_config = ConfigDict(from_attributes=True)
