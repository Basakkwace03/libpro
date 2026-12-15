from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict


class BorrowResponse(BaseModel):
    borrow_id: int
    user_id: int
    book_id: int
    copy_id: Optional[int] = None
    copy_barcode: Optional[str] = None
    processed_by: Optional[int] = None
    borrow_date: date
    due_date: date
    return_date: Optional[date] = None
    status: str

    model_config = ConfigDict(from_attributes=True)


class ReturnBookResponse(BaseModel):
    message: str
    borrow_id: int
    copy_id: Optional[int] = None
    copy_barcode: Optional[str] = None
    return_date: date
    status: str

