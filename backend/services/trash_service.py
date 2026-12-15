import json
from datetime import datetime
from typing import Optional
 
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
 
from models.book import Book
from models.borrow import Borrow
from models.borrow_request import BorrowRequest
from models.reservation import Reservation
from models.trash_record import TrashRecord
from services.audit_service import create_audit_log, snapshot_fields, to_json_text
 
 
BOOK_SNAPSHOT_FIELDS = (
    "book_id",
    "title",
    "author",
    "isbn",
    "publisher",
    "publication_year",
    "category",
    "location",
    "total_copies",
    "available_copies",
    "is_active",
)
 
 
def _actor_role(actor) -> str:
    return str(getattr(actor, "role", "SYSTEM") or "SYSTEM").upper()
 
 
def soft_delete_book(
    db: Session,
    *,
    book: Book,
    actor,
    reason: str,
) -> TrashRecord:
    if not book.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Book is already in Trash.",
        )
 
    active_borrow = (
        db.query(Borrow)
        .filter(
            Borrow.book_id == book.book_id,
            Borrow.return_date.is_(None),
        )
        .first()
    )
 
    if active_borrow:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A currently borrowed book cannot be moved to Trash.",
        )
 
    now = datetime.utcnow()
    snapshot = snapshot_fields(book, BOOK_SNAPSHOT_FIELDS)
 
    trash_record = TrashRecord(
        record_type="BOOK",
        record_id=book.book_id,
        display_name=f"{book.title} by {book.author}",
        snapshot=to_json_text(snapshot) or "{}",
        status="Deleted",
        deleted_by=actor.user_id,
        deleted_by_role=_actor_role(actor),
        deletion_reason=reason,
        deleted_at=now,
    )
 
    book.is_active = False
    book.deleted_at = now
    book.deleted_by = actor.user_id
    book.deletion_reason = reason
 
    db.add(trash_record)
    db.flush()
 
    create_audit_log(
        db,
        actor=actor,
        action="SOFT_DELETE",
        module="Trash/Bin",
        record_type="Book",
        record_id=book.book_id,
        description=f"Moved book '{book.title}' to Trash.",
        previous_data=snapshot,
        new_data={"is_active": False},
        reason=reason,
    )
 
    return trash_record
 
 
def get_latest_book_trash_record(
    db: Session,
    book_id: int,
) -> Optional[TrashRecord]:
    return (
        db.query(TrashRecord)
        .filter(
            TrashRecord.record_type == "BOOK",
            TrashRecord.record_id == book_id,
            TrashRecord.status == "Deleted",
        )
        .order_by(TrashRecord.deleted_at.desc())
        .first()
    )
 
 
def restore_trash_record(
    db: Session,
    *,
    trash_record: TrashRecord,
    actor,
    reason: Optional[str] = None,
) -> TrashRecord:
    if trash_record.status != "Deleted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only deleted records can be restored.",
        )
 
    if trash_record.record_type != "BOOK":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This record type is not currently restorable.",
        )
 
    book = (
        db.query(Book)
        .filter(Book.book_id == trash_record.record_id)
        .first()
    )
 
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The deleted book record no longer exists.",
        )
 
    now = datetime.utcnow()
    book.is_active = True
    book.deleted_at = None
    book.deleted_by = None
    book.deletion_reason = None
 
    trash_record.status = "Restored"
    trash_record.restored_by = actor.user_id
    trash_record.restored_at = now
    trash_record.restoration_reason = reason
 
    create_audit_log(
        db,
        actor=actor,
        action="RESTORE",
        module="Trash/Bin",
        record_type="Book",
        record_id=book.book_id,
        description=f"Restored book '{book.title}' from Trash.",
        previous_data={"is_active": False},
        new_data={"is_active": True},
        reason=reason,
    )
 
    db.flush()
    return trash_record
 
 
def purge_trash_record(
    db: Session,
    *,
    trash_record: TrashRecord,
    actor,
    reason: Optional[str] = None,
) -> TrashRecord:
    if _actor_role(actor) not in {"ADMIN", "ADMINISTRATOR"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an administrator can permanently purge Trash records.",
        )
 
    if trash_record.status != "Deleted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only deleted records can be permanently purged.",
        )
 
    if trash_record.record_type != "BOOK":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This record type cannot be purged.",
        )
 
    book = (
        db.query(Book)
        .filter(Book.book_id == trash_record.record_id)
        .first()
    )
 
    if book:
        has_history = any(
            (
                db.query(model)
                .filter(getattr(model, "book_id") == book.book_id)
                .first()
            )
            is not None
            for model in (Borrow, BorrowRequest, Reservation)
        )
 
        if has_history:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "This book has transaction history and must remain preserved. "
                    "Restore it or leave it in Trash."
                ),
            )
 
        db.delete(book)
 
    now = datetime.utcnow()
    trash_record.status = "Purged"
    trash_record.purged_by = actor.user_id
    trash_record.purged_at = now
    trash_record.purge_reason = reason
 
    create_audit_log(
        db,
        actor=actor,
        action="PERMANENT_PURGE",
        module="Trash/Bin",
        record_type="Book",
        record_id=trash_record.record_id,
        description=f"Permanently purged '{trash_record.display_name}'.",
        previous_data=json.loads(trash_record.snapshot),
        new_data={"status": "Purged"},
        reason=reason,
    )
 
    db.flush()
    return trash_record
