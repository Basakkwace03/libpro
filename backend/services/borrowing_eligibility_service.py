from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
 
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
 
from core.constants import BorrowStatus, FineStatus
from models.book import Book
from models.borrow import Borrow
from models.fine import Fine
from models.user import User
from services.system_settings_service import (
    get_decimal_setting,
    get_integer_setting,
    seed_default_settings,
)
 
 
@dataclass
class BorrowingEligibilityResult:
    eligible: bool
    reasons: list[str] = field(default_factory=list)
    active_loan_count: int = 0
    maximum_books: int = 0
    outstanding_fine: Decimal = Decimal("0.00")
    maximum_outstanding_fine: Decimal = Decimal("0.00")
 
 
def evaluate_borrowing_eligibility(
    db: Session,
    member_id: int,
    book_id: int | None = None,
) -> BorrowingEligibilityResult:
    """Evaluate all current rules before borrowing or collection."""
 
    seed_default_settings(db)
 
    user = (
        db.query(User)
        .filter(User.user_id == member_id)
        .first()
    )
 
    maximum_books = get_integer_setting(db, "maximum_books_per_member")
    maximum_fine = get_decimal_setting(db, "maximum_outstanding_fine")
 
    reasons: list[str] = []
 
    if not user:
        reasons.append("Member account was not found.")
    elif not user.is_active:
        reasons.append("Member account is inactive.")
 
    active_loan_query = db.query(Borrow).filter(
        Borrow.user_id == member_id,
        Borrow.return_date.is_(None),
        Borrow.status.in_([BorrowStatus.BORROWED, BorrowStatus.OVERDUE]),
    )
    active_loan_count = active_loan_query.count()
 
    if active_loan_count >= maximum_books:
        reasons.append(
            f"Maximum active-loan limit of {maximum_books} has been reached."
        )
 
    overdue_loan = active_loan_query.filter(
        Borrow.due_date < date.today()
    ).first()
 
    if overdue_loan:
        reasons.append("An overdue book must be returned before another loan.")
 
    outstanding_value = (
        db.query(func.coalesce(func.sum(Fine.amount), 0.0))
        .filter(
            Fine.user_id == member_id,
            Fine.status == FineStatus.UNPAID,
        )
        .scalar()
    )
    outstanding_fine = Decimal(str(outstanding_value or 0)).quantize(
        Decimal("0.01")
    )
 
    if outstanding_fine > maximum_fine:
        reasons.append(
            "Outstanding unpaid fines exceed the configured borrowing limit."
        )
 
    if book_id is not None:
        book = (
            db.query(Book)
            .filter(Book.book_id == book_id)
            .first()
        )
 
        if not book or not book.is_active:
            reasons.append("The selected book is not active in the catalogue.")
        else:
            duplicate_loan = active_loan_query.filter(
                Borrow.book_id == book_id
            ).first()
 
            if duplicate_loan:
                reasons.append("This member already has an active loan for this book.")
 
    return BorrowingEligibilityResult(
        eligible=not reasons,
        reasons=reasons,
        active_loan_count=active_loan_count,
        maximum_books=maximum_books,
        outstanding_fine=outstanding_fine,
        maximum_outstanding_fine=maximum_fine,
    )
 
 
def enforce_borrowing_eligibility(
    db: Session,
    member_id: int,
    book_id: int | None = None,
) -> BorrowingEligibilityResult:
    result = evaluate_borrowing_eligibility(db, member_id, book_id)
 
    if not result.eligible:
        raise HTTPException(
            status_code=400,
            detail="Borrowing restricted: " + " ".join(result.reasons),
        )
 
    return result
