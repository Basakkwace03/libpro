from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


class Fine(Base):

    __tablename__ = "fines"

    fine_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    borrow_id = Column(
        Integer,
        ForeignKey("borrows.id"),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    amount = Column(
        Float,
        nullable=False
    )

    reason = Column(
        String(255),
        nullable=False
    )

    status = Column(
        String(20),
        default="Unpaid"
    )

    issued_date = Column(
        DateTime,
        default=datetime.utcnow
    )

    borrow = relationship(
        "Borrow",
        back_populates="fine"
    )

    user = relationship(
        "User",
        back_populates="fines"
    )
