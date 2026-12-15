from datetime import datetime
 
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
 
from database import Base
 
 
class TrashRecord(Base):
    """Tracks soft-deleted records and their restoration/purge history."""
 
    __tablename__ = "trash_records"
 
    trash_id = Column(Integer, primary_key=True, index=True)
    record_type = Column(String(60), nullable=False, index=True)
    record_id = Column(Integer, nullable=False, index=True)
    display_name = Column(String(255), nullable=False)
    snapshot = Column(Text, nullable=False)
 
    status = Column(
        String(20),
        nullable=False,
        default="Deleted",
        index=True,
    )
 
    deleted_by = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    deleted_by_role = Column(String(30), nullable=False)
    deletion_reason = Column(String(255), nullable=False)
    deleted_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        index=True,
    )
 
    restored_by = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    )
    restored_at = Column(DateTime, nullable=True)
    restoration_reason = Column(String(255), nullable=True)
 
    purged_by = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    )
    purged_at = Column(DateTime, nullable=True)
    purge_reason = Column(String(255), nullable=True)
