from datetime import datetime
 
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
 
from database import Base
 
 
class AuditLog(Base):
    """Immutable record of an important action performed in Library Pro."""
 
    __tablename__ = "audit_logs"
 
    audit_id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    actor_role = Column(String(30), nullable=False, default="SYSTEM")
    action = Column(String(60), nullable=False, index=True)
    module = Column(String(60), nullable=False, index=True)
    record_type = Column(String(60), nullable=False, index=True)
    record_id = Column(Integer, nullable=True, index=True)
    description = Column(String(255), nullable=False)
    previous_data = Column(Text, nullable=True)
    new_data = Column(Text, nullable=True)
    reason = Column(String(255), nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )
