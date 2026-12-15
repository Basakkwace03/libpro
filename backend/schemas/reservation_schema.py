from pydantic import BaseModel
from datetime import datetime


class ReservationCreate(BaseModel):
    book_id: int


class ReservationResponse(BaseModel):
    reservation_id: int
    user_id: int
    book_id: int
    reservation_date: datetime
    status: str

    class Config:
        from_attributes = True
