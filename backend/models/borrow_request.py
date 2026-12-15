from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    ForeignKey
)
 
from sqlalchemy.orm import relationship
 
from database import Base
 
from core.constants import BorrowRequestStatus
 
 
class BorrowRequest(Base):
    """
    Stores requests submitted by members
    to borrow books.
 
    A librarian reviews each request.
 
    If approved:
        • Borrow record is created.
        • Available copies decrease.
 
    If rejected:
        • Request remains for audit purposes.
    """
 
    __tablename__ = "borrow_requests"
 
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
 
    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )
 
    approved_by = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=True
    )
 
    # ======================================================
    # Request Details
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
        default=BorrowRequestStatus.PENDING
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
        back_populates="borrow_requests"
    )
 
    # Librarian approving request
 
    librarian = relationship(
        "User",
        foreign_keys=[approved_by],
        back_populates="approved_borrow_requests"
    )
 
    # Requested book
 
    book = relationship(
        "Book",
        back_populates="borrow_requests"
    )
