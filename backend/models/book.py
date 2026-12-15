from sqlalchemy import Column, Integer, String, Boolean

from sqlalchemy.orm import relationship
from database import Base


class Book(Base):
    __tablename__ = "books"

    book_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    title = Column(
        String,
        nullable=False
    )

    author = Column(
        String,
        nullable=False
    )

    isbn = Column(
        String,
        unique=True,
        nullable=False
    )

    total_copies = Column(
        Integer,
        default=1
    )

    available_copies = Column(
        Integer,
        default=1
    )

    is_active = Column(
        Boolean,
        default=True
    )
    
    borrows = relationship(
        "Borrow",
        back_populates="book"
    )
    reservations = relationship(
         "Reservation",
         back_populates="book"
    )

