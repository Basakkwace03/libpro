from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ==========================================================
# MEMBER SUBMITS REQUEST
# ==========================================================

class BorrowRequestCreate(BaseModel):
    book_id: int


# ==========================================================
# LIBRARIAN APPROVES / REJECTS
# ==========================================================

class BorrowRequestApproval(BaseModel):
    approved: bool
    remarks: Optional[str] = None


# ==========================================================
# RESPONSE MODEL
# ==========================================================

class BorrowRequestResponse(BaseModel):

    request_id: int

    member_id: int

    book_id: int

    approved_by: Optional[int] = None

    request_date: date

    approved_date: Optional[date] = None

    status: str

    remarks: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True
    )
