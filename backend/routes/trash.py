from datetime import date, datetime, time
 
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from database import get_db
from models.trash_record import TrashRecord
from models.user import User
from schemas.trash_schema import TrashActionRequest, TrashRecordResponse
from services.trash_service import purge_trash_record, restore_trash_record
 
 
router = APIRouter(prefix="/trash", tags=["Trash/Bin"])
TRASH_ROLES = ("ADMIN", "ADMINISTRATOR", "LIBRARIAN")
 
 
def _role(user: User) -> str:
    return str(user.role or "").upper()
 
 
def _get_record(db: Session, trash_id: int) -> TrashRecord:
    record = (
        db.query(TrashRecord)
        .filter(TrashRecord.trash_id == trash_id)
        .first()
    )
 
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trash record not found.",
        )
 
    return record
 
 
def _ensure_librarian_scope(current_user: User, record: TrashRecord) -> None:
    if _role(current_user) == "LIBRARIAN" and record.record_type != "BOOK":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Librarians can manage catalogue Trash records only.",
        )
 
 
@router.get("/", response_model=list[TrashRecordResponse])
def list_trash_records(
    record_type: str | None = None,
    trash_status: str | None = Query(default="Deleted", alias="status"),
    deleted_by: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*TRASH_ROLES)),
):
    query = db.query(TrashRecord)
 
    if _role(current_user) == "LIBRARIAN":
        query = query.filter(TrashRecord.record_type == "BOOK")
 
    if record_type:
        query = query.filter(TrashRecord.record_type == record_type.upper())
    if trash_status:
        query = query.filter(TrashRecord.status == trash_status)
    if deleted_by is not None:
        query = query.filter(TrashRecord.deleted_by == deleted_by)
    if date_from:
        query = query.filter(
            TrashRecord.deleted_at >= datetime.combine(date_from, time.min)
        )
    if date_to:
        query = query.filter(
            TrashRecord.deleted_at <= datetime.combine(date_to, time.max)
        )
 
    return query.order_by(TrashRecord.deleted_at.desc()).all()
 
 
@router.put("/{trash_id}/restore", response_model=TrashRecordResponse)
def restore_record(
    trash_id: int,
    payload: TrashActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*TRASH_ROLES)),
):
    record = _get_record(db, trash_id)
    _ensure_librarian_scope(current_user, record)
 
    restore_trash_record(
        db,
        trash_record=record,
        actor=current_user,
        reason=payload.reason,
    )
 
    db.commit()
    db.refresh(record)
    return record
 
 
@router.delete("/{trash_id}/purge", response_model=TrashRecordResponse)
def purge_record(
    trash_id: int,
    reason: str | None = Query(default=None, max_length=255),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("ADMIN", "ADMINISTRATOR")),
):
    record = _get_record(db, trash_id)
 
    purge_trash_record(
        db,
        trash_record=record,
        actor=current_user,
        reason=reason,
    )
 
    db.commit()
    db.refresh(record)
    return record
