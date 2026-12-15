from datetime import datetime
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from core.constants import BookCopyStatus, ReservationStatus
from models.book import Book
from models.book_copy import BookCopy
from models.borrow import Borrow
from models.reservation import Reservation


def generate_barcode(db: Session, book_id: int, copy_number: int) -> str:
    """Generate a stable, unique internal barcode value."""
    base = f"LP-{book_id:06d}-{copy_number:04d}"
    candidate = base
    suffix = 1
    while db.query(BookCopy).filter(BookCopy.barcode == candidate).first():
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


def next_copy_number(db: Session, book_id: int) -> int:
    highest = (
        db.query(func.max(BookCopy.copy_number))
        .filter(BookCopy.book_id == book_id)
        .scalar()
    )
    return int(highest or 0) + 1


def synchronize_book_inventory(db: Session, book_id: int) -> Optional[Book]:
    book = db.query(Book).filter(Book.book_id == book_id).first()
    if not book:
        return None

    active_copies = (
        db.query(BookCopy)
        .filter(
            BookCopy.book_id == book_id,
            BookCopy.is_active.is_(True),
            BookCopy.status != BookCopyStatus.WITHDRAWN,
        )
        .all()
    )
    book.total_copies = len(active_copies)
    book.available_copies = sum(
        1 for copy in active_copies if copy.status == BookCopyStatus.AVAILABLE
    )
    db.flush()
    return book


def create_copy(
    db: Session,
    book: Book,
    barcode: Optional[str] = None,
    shelf_location: Optional[str] = None,
    condition: str = "Good",
    acquisition_date=None,
) -> BookCopy:
    copy_number = next_copy_number(db, book.book_id)
    resolved_barcode = (barcode or "").strip() or generate_barcode(
        db,
        book.book_id,
        copy_number,
    )

    duplicate = db.query(BookCopy).filter(BookCopy.barcode == resolved_barcode).first()
    if duplicate:
        raise ValueError("A book copy with this barcode already exists.")

    copy = BookCopy(
        book_id=book.book_id,
        barcode=resolved_barcode,
        copy_number=copy_number,
        shelf_location=(shelf_location or book.location or None),
        condition=condition,
        status=BookCopyStatus.AVAILABLE,
        acquisition_date=acquisition_date,
        is_active=True,
    )
    db.add(copy)
    db.flush()
    synchronize_book_inventory(db, book.book_id)
    return copy


def create_initial_copies(db: Session, book: Book, count: int) -> list[BookCopy]:
    created = []
    for _ in range(max(int(count), 0)):
        created.append(create_copy(db=db, book=book))
    return created


def resize_book_copies(db: Session, book: Book, target_total: int) -> None:
    active_copies = (
        db.query(BookCopy)
        .filter(
            BookCopy.book_id == book.book_id,
            BookCopy.is_active.is_(True),
            BookCopy.status != BookCopyStatus.WITHDRAWN,
        )
        .order_by(BookCopy.copy_number.desc())
        .all()
    )
    current_total = len(active_copies)

    if target_total > current_total:
        create_initial_copies(db, book, target_total - current_total)
    elif target_total < current_total:
        number_to_withdraw = current_total - target_total
        removable = [
            copy for copy in active_copies
            if copy.status == BookCopyStatus.AVAILABLE
        ]
        if len(removable) < number_to_withdraw:
            raise ValueError(
                "The total cannot be reduced below copies that are borrowed, "
                "reserved, damaged, lost, or under repair."
            )

        for copy in removable[:number_to_withdraw]:
            copy.status = BookCopyStatus.WITHDRAWN
            copy.is_active = False
            copy.withdrawn_at = datetime.utcnow()
            copy.withdrawal_reason = "Inventory quantity reduced from the book record."

    synchronize_book_inventory(db, book.book_id)


def get_available_copy(
    db: Session,
    book_id: int,
    preferred_copy_id: Optional[int] = None,
) -> Optional[BookCopy]:
    query = db.query(BookCopy).filter(
        BookCopy.book_id == book_id,
        BookCopy.is_active.is_(True),
        BookCopy.status == BookCopyStatus.AVAILABLE,
    )
    if preferred_copy_id is not None:
        query = query.filter(BookCopy.copy_id == preferred_copy_id)
    return query.order_by(BookCopy.copy_number.asc()).with_for_update().first()


def assign_copy_for_borrow(
    db: Session,
    book_id: int,
    preferred_copy_id: Optional[int] = None,
) -> BookCopy:
    copy = get_available_copy(db, book_id, preferred_copy_id)
    if not copy:
        raise ValueError("No available physical copy exists for this book.")
    copy.status = BookCopyStatus.BORROWED
    db.flush()
    synchronize_book_inventory(db, book_id)
    return copy


def reserve_available_copy(db: Session, book_id: int) -> Optional[BookCopy]:
    copy = get_available_copy(db, book_id)
    if not copy:
        return None
    copy.status = BookCopyStatus.RESERVED
    db.flush()
    synchronize_book_inventory(db, book_id)
    return copy


def release_copy(db: Session, copy_id: Optional[int]) -> Optional[BookCopy]:
    if copy_id is None:
        return None
    copy = db.query(BookCopy).filter(BookCopy.copy_id == copy_id).first()
    if not copy:
        return None
    if copy.is_active and copy.status in {
        BookCopyStatus.BORROWED,
        BookCopyStatus.RESERVED,
    }:
        copy.status = BookCopyStatus.AVAILABLE
        db.flush()
        synchronize_book_inventory(db, copy.book_id)
    return copy


def backfill_book_copies(db: Session) -> None:
    """Create copy rows for legacy titles and connect active transactions."""
    books = db.query(Book).order_by(Book.book_id.asc()).all()

    for book in books:
        existing_count = (
            db.query(BookCopy)
            .filter(BookCopy.book_id == book.book_id)
            .count()
        )
        missing = max(int(book.total_copies or 0) - existing_count, 0)
        create_initial_copies(db, book, missing)

    open_borrows = (
        db.query(Borrow)
        .filter(Borrow.return_date.is_(None), Borrow.copy_id.is_(None))
        .order_by(Borrow.borrow_id.asc())
        .all()
    )
    for borrow in open_borrows:
        copy = get_available_copy(db, borrow.book_id)
        if copy:
            copy.status = BookCopyStatus.BORROWED
            borrow.copy_id = copy.copy_id

    ready_reservations = (
        db.query(Reservation)
        .filter(
            Reservation.status == ReservationStatus.READY_FOR_PICKUP,
            Reservation.copy_id.is_(None),
        )
        .order_by(Reservation.reservation_id.asc())
        .all()
    )
    for reservation in ready_reservations:
        copy = get_available_copy(db, reservation.book_id)
        if copy:
            copy.status = BookCopyStatus.RESERVED
            reservation.copy_id = copy.copy_id

    for book in books:
        synchronize_book_inventory(db, book.book_id)

    db.flush()

