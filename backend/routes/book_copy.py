from datetime import datetime
 
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from core.constants import BookCopyStatus
from database import get_db
from models.book import Book
from models.book_copy import BookCopy
from schemas.book_copy_schema import (
    BookCopyCreate,
    BookCopyResponse,
    BookCopySummaryResponse,
    BookCopyUpdate,
)
from services.audit_service import create_audit_log, snapshot_fields
from services.book_copy_service import (
    create_copy,
    synchronize_book_inventory,
)
 
 
router = APIRouter(prefix="/book-copies", tags=["Book Copies"])
COPY_AUDIT_FIELDS = (
    "copy_id",
    "book_id",
    "barcode",
    "copy_number",
    "shelf_location",
    "condition",
    "status",
    "acquisition_date",
    "is_active",
)
 
 
def _get_copy(db: Session, copy_id: int) -> BookCopy:
    copy = db.query(BookCopy).filter(BookCopy.copy_id == copy_id).first()
    if not copy:
        raise HTTPException(status_code=404, detail="Book copy not found.")
    return copy
 
 
@router.post(
    "/",
    response_model=BookCopyResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_book_copy(
    payload: BookCopyCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    book = (
        db.query(Book)
        .filter(Book.book_id == payload.book_id, Book.is_active.is_(True))
        .first()
    )
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
 
    try:
        copy = create_copy(
            db=db,
            book=book,
            barcode=payload.barcode,
            shelf_location=payload.shelf_location,
            condition=payload.condition,
            acquisition_date=payload.acquisition_date,
        )
    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error)) from error
 
    create_audit_log(
        db,
        actor=current_user,
        action="BOOK_COPY_CREATED",
        module="Book Copies",
        record_type="BookCopy",
        record_id=copy.copy_id,
        description=(
            f"Created copy {copy.copy_number} of '{book.title}' "
            f"with barcode {copy.barcode}."
        ),
        new_data=snapshot_fields(copy, COPY_AUDIT_FIELDS),
    )
    db.commit()
    db.refresh(copy)
    return copy
 
 
@router.get("/book/{book_id}", response_model=list[BookCopyResponse])
def copies_for_book(
    book_id: int,
    include_withdrawn: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    query = db.query(BookCopy).filter(BookCopy.book_id == book_id)
    if not include_withdrawn:
        query = query.filter(
            BookCopy.is_active.is_(True),
            BookCopy.status != BookCopyStatus.WITHDRAWN,
        )
    return query.order_by(BookCopy.copy_number.asc()).all()
 
 
@router.get(
    "/book/{book_id}/summary",
    response_model=BookCopySummaryResponse,
)
def copy_summary(
    book_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    book = db.query(Book).filter(Book.book_id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
 
    rows = (
        db.query(BookCopy.status, func.count(BookCopy.copy_id))
        .filter(BookCopy.book_id == book_id, BookCopy.is_active.is_(True))
        .group_by(BookCopy.status)
        .all()
    )
    counts = {row[0]: row[1] for row in rows}
    unavailable = sum(
        counts.get(value, 0)
        for value in (
            BookCopyStatus.LOST,
            BookCopyStatus.DAMAGED,
            BookCopyStatus.UNDER_REPAIR,
            BookCopyStatus.WITHDRAWN,
        )
    )
    return BookCopySummaryResponse(
        book_id=book.book_id,
        title=book.title,
        total_copies=book.total_copies,
        available=counts.get(BookCopyStatus.AVAILABLE, 0),
        borrowed=counts.get(BookCopyStatus.BORROWED, 0),
        reserved=counts.get(BookCopyStatus.RESERVED, 0),
        unavailable=unavailable,
    )
 
 
@router.get("/barcode/{barcode}", response_model=BookCopyResponse)
def find_by_barcode(
    barcode: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    copy = (
        db.query(BookCopy)
        .filter(BookCopy.barcode == barcode.strip())
        .first()
    )
    if not copy:
        raise HTTPException(status_code=404, detail="Barcode not found.")
    return copy
 
 
@router.get("/{copy_id}", response_model=BookCopyResponse)
def get_copy(
    copy_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    return _get_copy(db, copy_id)
 
 
@router.put("/{copy_id}", response_model=BookCopyResponse)
def update_copy(
    copy_id: int,
    payload: BookCopyUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    copy = _get_copy(db, copy_id)
    previous = snapshot_fields(copy, COPY_AUDIT_FIELDS)
    update_data = payload.model_dump(exclude_unset=True)
    reason = update_data.pop("reason", None)
 
    if "barcode" in update_data and update_data["barcode"] != copy.barcode:
        duplicate = (
            db.query(BookCopy)
            .filter(
                BookCopy.barcode == update_data["barcode"],
                BookCopy.copy_id != copy.copy_id,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=400,
                detail="A book copy with this barcode already exists.",
            )
 
    requested_status = update_data.get("status")
    if (
        requested_status is not None
        and requested_status != copy.status
        and (
            copy.status in BookCopyStatus.CIRCULATION_MANAGED
            or requested_status in BookCopyStatus.CIRCULATION_MANAGED
        )
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "Borrowed and reserved statuses are controlled by circulation "
                "workflows and cannot be set manually."
            ),
        )
 
    for key, value in update_data.items():
        setattr(copy, key, value)
 
    if copy.status == BookCopyStatus.WITHDRAWN:
        if not reason or len(reason.strip()) < 3:
            raise HTTPException(
                status_code=400,
                detail="A meaningful withdrawal reason is required.",
            )
        copy.is_active = False
        copy.withdrawn_at = datetime.utcnow()
        copy.withdrawn_by = current_user.user_id
        copy.withdrawal_reason = reason.strip()
    elif not copy.is_active:
        copy.is_active = True
        copy.withdrawn_at = None
        copy.withdrawn_by = None
        copy.withdrawal_reason = None
 
    synchronize_book_inventory(db, copy.book_id)
    create_audit_log(
        db,
        actor=current_user,
        action="BOOK_COPY_UPDATED",
        module="Book Copies",
        record_type="BookCopy",
        record_id=copy.copy_id,
        description=f"Updated copy with barcode {copy.barcode}.",
        previous_data=previous,
        new_data=snapshot_fields(copy, COPY_AUDIT_FIELDS),
        reason=reason,
    )
    db.commit()
    db.refresh(copy)
    return copy
