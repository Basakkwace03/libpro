from datetime import date
 
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from core.constants import BorrowStatus, NotificationType, ReturnRequestStatus
from database import get_db
from models.borrow import Borrow
from models.return_request import ReturnRequest
from schemas.return_request_schema import (
    ReturnRequestApproval,
    ReturnRequestCreate,
    ReturnRequestResponse,
)
from services.audit_service import create_audit_log
from services.book_copy_service import release_copy
from services.fine_service import create_or_update_overdue_fine
from services.notification_service import (
    create_internal_notification,
    create_librarian_notifications,
)
from services.reservation_service import promote_waiting_reservations
 
 
router = APIRouter(prefix="/return-requests", tags=["Return Requests"])
 
 
@router.post("/", response_model=ReturnRequestResponse)
def submit_return_request(
    request: ReturnRequestCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("MEMBER")),
):
    borrow = db.query(Borrow).filter(Borrow.borrow_id == request.borrow_id).first()
    if not borrow:
        raise HTTPException(status_code=404, detail="Borrow record not found.")
    if borrow.user_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="You cannot return another member's borrowed book.",
        )
    if borrow.return_date is not None:
        raise HTTPException(status_code=400, detail="Book has already been returned.")
 
    existing_request = (
        db.query(ReturnRequest)
        .filter(
            ReturnRequest.borrow_id == borrow.borrow_id,
            ReturnRequest.status == ReturnRequestStatus.PENDING,
        )
        .first()
    )
    if existing_request:
        raise HTTPException(
            status_code=400,
            detail="A pending return request already exists.",
        )
 
    return_request = ReturnRequest(
        borrow_id=borrow.borrow_id,
        member_id=current_user.user_id,
        request_date=date.today(),
        status=ReturnRequestStatus.PENDING,
    )
    db.add(return_request)
    db.flush()
 
    create_librarian_notifications(
        db=db,
        title="New Return Request",
        message=(
            f"{current_user.full_name} submitted a return request for "
            f"Borrow #{borrow.borrow_id} (barcode: "
            f"{borrow.copy_barcode or 'legacy copy'})."
        ),
        notification_type=NotificationType.RETURN_REQUEST,
    )
    create_audit_log(
        db,
        actor=current_user,
        action="RETURN_REQUEST_CREATED",
        module="Returns",
        record_type="ReturnRequest",
        record_id=return_request.request_id,
        description=f"Requested return of Borrow ID {borrow.borrow_id}.",
        new_data={
            "borrow_id": borrow.borrow_id,
            "copy_id": borrow.copy_id,
            "status": ReturnRequestStatus.PENDING,
        },
    )
 
    db.commit()
    db.refresh(return_request)
    return return_request
 
 
@router.get("/my", response_model=list[ReturnRequestResponse])
def get_my_return_requests(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("MEMBER")),
):
    return (
        db.query(ReturnRequest)
        .filter(ReturnRequest.member_id == current_user.user_id)
        .order_by(ReturnRequest.request_id.desc())
        .all()
    )
 
 
@router.get("/pending", response_model=list[ReturnRequestResponse])
def pending_returns(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    return (
        db.query(ReturnRequest)
        .filter(ReturnRequest.status == ReturnRequestStatus.PENDING)
        .order_by(ReturnRequest.request_id.asc())
        .all()
    )
 
 
@router.put("/{request_id}", response_model=ReturnRequestResponse)
def process_return_request(
    request_id: int,
    approval: ReturnRequestApproval,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("LIBRARIAN")),
):
    return_request = (
        db.query(ReturnRequest)
        .filter(ReturnRequest.request_id == request_id)
        .first()
    )
    if not return_request:
        raise HTTPException(status_code=404, detail="Return request not found.")
    if return_request.status != ReturnRequestStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail="This return request has already been processed.",
        )
 
    borrow = db.query(Borrow).filter(Borrow.borrow_id == return_request.borrow_id).first()
    if not borrow:
        raise HTTPException(status_code=404, detail="Borrow record not found.")
 
    return_request.approved_by = current_user.user_id
    return_request.approved_date = date.today()
    return_request.remarks = approval.remarks
 
    if approval.approved:
        if borrow.return_date is not None:
            raise HTTPException(
                status_code=400,
                detail="This borrowed book has already been returned.",
            )
 
        return_date = date.today()
        borrow.return_date = return_date
        borrow.status = BorrowStatus.RETURNED
        copy = release_copy(db, borrow.copy_id)
        fine = create_or_update_overdue_fine(
            db=db,
            borrow=borrow,
            calculation_date=return_date,
        )
        promote_waiting_reservations(db, borrow.book_id, return_date)
        return_request.status = ReturnRequestStatus.APPROVED
 
        create_internal_notification(
            db=db,
            user_id=return_request.member_id,
            title="Return Request Approved",
            message=(
                f"Your return request for Borrow #{borrow.borrow_id} was approved. "
                f"Returned barcode: {copy.barcode if copy else 'legacy copy'}."
                + (
                    f" Fine #{fine.fine_id} was recorded."
                    if fine is not None
                    else ""
                )
            ),
            notification_type=NotificationType.RETURN_REQUEST,
        )
        create_audit_log(
            db,
            actor=current_user,
            action="RETURN_APPROVED",
            module="Returns",
            record_type="ReturnRequest",
            record_id=return_request.request_id,
            description=f"Approved return for Borrow ID {borrow.borrow_id}.",
            previous_data={"status": ReturnRequestStatus.PENDING},
            new_data={
                "status": ReturnRequestStatus.APPROVED,
                "borrow_status": BorrowStatus.RETURNED,
                "copy_id": borrow.copy_id,
                "fine_id": getattr(fine, "fine_id", None),
            },
            reason=approval.remarks,
        )
    else:
        return_request.status = ReturnRequestStatus.REJECTED
        create_internal_notification(
            db=db,
            user_id=return_request.member_id,
            title="Return Request Rejected",
            message=(
                f"Your return request for Borrow #{borrow.borrow_id} was rejected. "
                f"Remarks: {approval.remarks or 'No remarks provided.'}"
            ),
            notification_type=NotificationType.RETURN_REQUEST,
        )
        create_audit_log(
            db,
            actor=current_user,
            action="RETURN_REJECTED",
            module="Returns",
            record_type="ReturnRequest",
            record_id=return_request.request_id,
            description=f"Rejected return for Borrow ID {borrow.borrow_id}.",
            previous_data={"status": ReturnRequestStatus.PENDING},
            new_data={"status": ReturnRequestStatus.REJECTED},
            reason=approval.remarks,
        )
 
    try:
        db.commit()
        db.refresh(return_request)
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="The return request could not be processed.",
        ) from error
 
    return return_request
