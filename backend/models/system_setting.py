from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String
)

from database import Base


class SystemSetting(Base):
    """
    Stores configurable rules used throughout
    the Library Pro Management System.

    Examples:
    - Daily overdue fine rate
    - Standard borrowing duration
    - Maximum books per member
    - Maximum outstanding fine
    - Reservation collection period
    """

    __tablename__ = "system_settings"

    # ======================================================
    # Primary Key
    # ======================================================

    setting_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # ======================================================
    # Setting Information
    # ======================================================

    setting_key = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    setting_value = Column(
        String(255),
        nullable=False
    )

    value_type = Column(
        String(20),
        nullable=False,
        default="string"
    )

    description = Column(
        String(255),
        nullable=True
    )

    # ======================================================
    # Update Information
    # ======================================================

    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    updated_by = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=True
    )
