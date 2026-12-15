from sqlalchemy import Column, Integer, Date, String, ForeignKey

from database import Base


class Reservation(Base):

    __tablename__ = "reservations"

    reservation_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    member_id = Column(
        Integer,
        ForeignKey("members.member_id"),
        nullable=False
    )

    book_id = Column(
        Integer,
        ForeignKey("books.book_id"),
        nullable=False
    )

    reservation_date = Column(
        Date
    )

    status = Column(
        String(20),
        default="Pending"
    )
