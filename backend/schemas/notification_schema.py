from pydantic import BaseModel
from datetime import datetime


class NotificationCreate(BaseModel):
    message: str


class NotificationResponse(BaseModel):
    notification_id: int
    user_id: int
    message: str
    notification_date: datetime
    status: str

    class Config:
        from_attributes = True
