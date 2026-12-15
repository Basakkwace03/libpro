from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class Borrow(Base):
    __tablename__ = "borrows"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id")
    )

    book_id = Column(
        Integer,
        ForeignKey("books.id")
    )


    user = relationship(
        "User",
        back_populates="borrows"
    )


    book = relationship(
        "Book",
        back_populates="borrows"
    )
