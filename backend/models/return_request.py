from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    ForeignKey
)
 
from sqlalchemy.orm import relationship
 
from database import Base
 
from core.constants import ReturnRequestStatus
 
 
class ReturnRequest(Base):
    """
    Stores requests submitted by members
    to return borrowed books.
 
    A librarian reviews each request.
 
    If approved:
        • Borrow record is updated.
        • Book stock increases.
        • Fine is calculated (if overdue).
 
    If rejected:
        • Request remains for audit purposes.
    """
 
    __tablename__ = "return_requests"
 
    # ======================================================
    # Primary Key
    # ======================================================
 
    request_id = Column(
        Integer,
        primary_key=True,
        index=True
    )
 
    # ======================================================
    # Foreign Keys
    # ======================================================
 
    member_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )
 
    borrow_id = Column(
        Integer,
        ForeignKey("borrows.borrow_id"),
        nullable=False
    )
 
    approved_by = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=True
    )
 
    # ======================================================
    # Request Information
    # ======================================================
 
    request_date = Column(
        Date,
        nullable=False
    )
 
    approved_date = Column(
        Date,
        nullable=True
    )
 
    status = Column(
        String(20),
        nullable=False,
        default=ReturnRequestStatus.PENDING
    )
 
    remarks = Column(
        String(255),
        nullable=True
    )
 
    # ======================================================
    # Relationships
    # ======================================================
 
    # Member submitting request
 
    member = relationship(
        "User",
        foreign_keys=[member_id],
        back_populates="return_requests"
    )
 
    # Borrow transaction
 
    borrow = relationship(
        "Borrow",
        back_populates="return_requests"
    )
 
    # Librarian approving request
 
    librarian = relationship(
        "User",
        foreign_keys=[approved_by],
        back_populates="approved_return_requests"
    )
