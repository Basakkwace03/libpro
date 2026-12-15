from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


class Notification(Base):

    __tablename__ = "notifications"

    notification_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    message = Column(
        String(255),
        nullable=False
    )

    notification_date = Column(
        DateTime,
        default=datetime.utcnow
    )

    status = Column(
        String(20),
        default="Unread"
    )

    user = relationship(
        "User",
        back_populates="notifications"
    )
