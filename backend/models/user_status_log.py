from datetime import datetime
 
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
 
from database import Base
 
 
class UserStatusLog(Base):
    """Stores an auditable history of account activation changes."""
 
    __tablename__ = "user_status_logs"
 
    log_id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
 
    target_user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
 
    performed_by = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
 
    action = Column(
        String(20),
        nullable=False,
    )
 
    reason = Column(
        String(255),
        nullable=True,
    )
 
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
