from datetime import date, timedelta
 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from core.constants import (
    BorrowRequestStatus,
    BorrowStatus,
    NotificationType,
)
from database import get_db
from models.book import Book
from models.borrow import Borrow
from models.borrow_request import BorrowRequest
from schemas.borrow_request_schema import (
    BorrowRequestApproval,
    BorrowRequestCreate,
    BorrowRequestResponse,
)
from services.audit_service import create_audit_log
from services.book_copy_service import assign_copy_for_borrow
from services.borrowing_eligibility_service import enforce_borrowing_eligibility
from services.notification_service import (
    create_internal_notification,
    create_librarian_notifications,
)
from services.system_settings_service import get_integer_setting, seed_default_settings
 
 
router = APIRouter(prefix="/borrow-requests", tags=["Borrow Requests"])
 
 
@router.post("/", response_model=BorrowRequestResponse)
def create_borrow_request(
    request: BorrowRequestCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("MEMBER")),
):
    book = (
        db.query(Book)
        .filter(Book.book_id == request.book_id, Book.is_active.is_(True))
        .first()
    )
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
 
    enforce_borrowing_eligibility(
        db,
        member_id=current_user.user_id,
        book_id=request.book_id,
    )
 
    existing_request = (
        db.query(BorrowRequest)
        .filter(
            BorrowRequest.member_id == current_user.user_id,
            BorrowRequest.book_id == request.book_id,
            BorrowRequest.status == BorrowRequestStatus.PENDING,
        )
        .first()
    )
    if existing_request:
        raise HTTPException(
            status_code=400,
            detail="You already have a pending request for this book.",
        )
 
    borrow_request = BorrowRequest(
        member_id=current_user.user_id,
        book_id=request.book_id,
        request_date=date.today(),
        status=BorrowRequestStatus.PENDING,
    )
    db.add(borrow_request)
    db.flush()
 
    create_librarian_notifications(
        db=db,
        title="New Borrow Request",
        message=(
            f"{current_user.full_name} requested '{book.title}' "
            f"(Request #{borrow_request.request_id})."
        ),
        notification_type=NotificationType.BORROW_REQUEST,
    )
    create_audit_log(
        db,
        actor=current_user,
        action="BORROW_REQUEST_CREATED",
        module="Borrowing",
        record_type="BorrowRequest",
        record_id=borrow_request.request_id,
        description=f"Requested Book ID {request.book_id}.",
        new_data={
            "member_id": current_user.user_id,
            "book_id": request.book_id,
            "status": BorrowRequestStatus.PENDING,
        },
    )
 
    db.commit()
    db.refresh(borrow_request)
    return borrow_request
 
 
@router.get("/my", response_model=list[BorrowRequestResponse])
def my_borrow_requests(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("MEMBER")),
):
    return (
        db.query(BorrowRequest)
        .filter(BorrowRequest.member_id == current_user.user_id)
        .order_by(BorrowRequest.request_id.desc())
        .all()
    )
 
 
@router.get("/", response_model=list[BorrowRequestResponse])
def get_requests(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    return (
        db.query(BorrowRequest)
        .order_by(BorrowRequest.request_id.desc())
        .all()
    )
 
 
@router.put("/{request_id}", response_model=BorrowRequestResponse)
def review_request(
    request_id: int,
    approval: BorrowRequestApproval,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    borrow_request = (
        db.query(BorrowRequest)
        .filter(BorrowRequest.request_id == request_id)
        .first()
    )
    if not borrow_request:
        raise HTTPException(status_code=404, detail="Borrow request not found.")
    if borrow_request.status != BorrowRequestStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="This request has already been processed.",
        )
 
    book = (
        db.query(Book)
        .filter(
            Book.book_id == borrow_request.book_id,
            Book.is_active.is_(True),
        )
        .first()
    )
    if not book:
        raise HTTPException(status_code=404, detail="Book not found.")
 
    borrow_request.approved_by = current_user.user_id
    borrow_request.approved_date = date.today()
    borrow_request.remarks = approval.remarks
 
    if approval.approved:
        enforce_borrowing_eligibility(
            db,
            member_id=borrow_request.member_id,
            book_id=borrow_request.book_id,
        )
        try:
            copy = assign_copy_for_borrow(db, book.book_id)
        except ValueError as error:
            db.rollback()
            raise HTTPException(status_code=400, detail=str(error)) from error
 
        seed_default_settings(db)
        loan_duration_days = get_integer_setting(db, "loan_duration_days")
        current_date = date.today()
        borrow_request.status = BorrowRequestStatus.APPROVED
        borrow = Borrow(
            user_id=borrow_request.member_id,
            processed_by=current_user.user_id,
            book_id=book.book_id,
            copy_id=copy.copy_id,
            borrow_date=current_date,
            due_date=current_date + timedelta(days=loan_duration_days),
            status=BorrowStatus.BORROWED,
        )
        db.add(borrow)
        db.flush()
 
        create_internal_notification(
            db=db,
            user_id=borrow_request.member_id,
            title="Borrow Request Approved",
            message=(
                f"Your request for '{book.title}' was approved. "
                f"Copy barcode: {copy.barcode}. Due date: {borrow.due_date}."
            ),
            notification_type=NotificationType.BORROW_REQUEST,
        )
        create_audit_log(
            db,
            actor=current_user,
            action="BORROW_REQUEST_APPROVED",
            module="Borrowing",
            record_type="BorrowRequest",
            record_id=borrow_request.request_id,
            description=(
                f"Approved request and created Borrow ID {borrow.borrow_id}."
            ),
            previous_data={"status": BorrowRequestStatus.PENDING},
            new_data={
                "status": BorrowRequestStatus.APPROVED,
                "borrow_id": borrow.borrow_id,
                "copy_id": copy.copy_id,
                "barcode": copy.barcode,
                "due_date": borrow.due_date,
            },
            reason=approval.remarks,
        )
    else:
        borrow_request.status = BorrowRequestStatus.REJECTED
        create_internal_notification(
            db=db,
            user_id=borrow_request.member_id,
            title="Borrow Request Rejected",
            message=(
                f"Your request for '{book.title}' was rejected. "
                f"Remarks: {approval.remarks or 'No remarks provided.'}"
            ),
            notification_type=NotificationType.BORROW_REQUEST,
        )
        create_audit_log(
            db,
            actor=current_user,
            action="BORROW_REQUEST_REJECTED",
            module="Borrowing",
            record_type="BorrowRequest",
            record_id=borrow_request.request_id,
            description="Rejected a member's borrow request.",
            previous_data={"status": BorrowRequestStatus.PENDING},
            new_data={"status": BorrowRequestStatus.REJECTED},
            reason=approval.remarks,
        )
 
    db.commit()
    db.refresh(borrow_request)
    return borrow_request
