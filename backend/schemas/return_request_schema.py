from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict


# ==========================================================
# MEMBER SUBMITS RETURN REQUEST
# ==========================================================

class ReturnRequestCreate(BaseModel):
    """
    A member requests to return a borrowed book.

    The authenticated member is identified from the JWT,
    therefore only the borrow transaction is required.
    """

    borrow_id: int


# ==========================================================
# LIBRARIAN REVIEWS RETURN REQUEST
# ==========================================================

class ReturnRequestApproval(BaseModel):
    """
    Used by librarians to approve or reject
    a return request.
    """

    approved: bool

    remarks: Optional[str] = None


# ==========================================================
# RETURN REQUEST RESPONSE
# ==========================================================

class ReturnRequestResponse(BaseModel):

    request_id: int

    borrow_id: int

    member_id: int

    approved_by: Optional[int] = None

    request_date: date

    approved_date: Optional[date] = None

    status: str

    remarks: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True
    )
