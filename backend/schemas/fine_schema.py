from pydantic import BaseModel
from datetime import datetime


class FineCreate(BaseModel):
    borrow_id: int
    amount: float
    reason: str


class FineResponse(BaseModel):
    fine_id: int
    borrow_id: int
    user_id: int
    amount: float
    reason: str
    payment_status: str
    fine_date: datetime

    class Config:
        from_attributes = True
