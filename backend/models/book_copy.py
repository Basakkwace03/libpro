from datetime import date
 
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
 
from core.constants import BookCopyCondition, BookCopyStatus
from database import Base
 
 
class BookCopy(Base):
    """Represents one identifiable physical copy of a catalogue title."""
 
    __tablename__ = "book_copies"
    __table_args__ = (
        UniqueConstraint("book_id", "copy_number", name="uq_book_copy_number"),
    )
 
    copy_id = Column(Integer, primary_key=True, index=True)
    book_id = Column(
        Integer,
        ForeignKey("books.book_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    barcode = Column(String(80), nullable=False, unique=True, index=True)
    copy_number = Column(Integer, nullable=False)
    shelf_location = Column(String(120), nullable=True)
    condition = Column(
        String(30),
        nullable=False,
        default=BookCopyCondition.GOOD,
    )
    status = Column(
        String(30),
        nullable=False,
        default=BookCopyStatus.AVAILABLE,
        index=True,
    )
    acquisition_date = Column(Date, nullable=True, default=date.today)
    is_active = Column(Boolean, nullable=False, default=True)
    withdrawn_at = Column(DateTime, nullable=True)
    withdrawn_by = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    )
    withdrawal_reason = Column(String(255), nullable=True)
 
    book = relationship("Book", back_populates="copies")
    borrows = relationship("Borrow", back_populates="copy")
    reservations = relationship("Reservation", back_populates="copy")
