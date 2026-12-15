from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.fine import Fine
from models.borrow import Borrow
from schemas.fine_schema import FineCreate, FineResponse
from routes.auth import get_current_user


router = APIRouter(
    tags=["Fines"]
)


@router.post("/", response_model=FineResponse)
def create_fine(
    fine: FineCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    if current_user.role != "librarian":
        raise HTTPException(
            status_code=403,
            detail="Only librarians can create fines."
        )

    borrow = db.query(Borrow).filter(
        Borrow.id == fine.borrow_id
    ).first()

    if not borrow:
        raise HTTPException(
            status_code=404,
            detail="Borrow record not found."
        )

    new_fine = Fine(
        borrow_id=fine.borrow_id,
        user_id=borrow.user_id,
        amount=fine.amount,
        reason=fine.reason
    )

    db.add(new_fine)
    db.commit()
    db.refresh(new_fine)

    return new_fine


@router.get("/", response_model=list[FineResponse])
def get_all_fines(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    if current_user.role != "librarian":
        raise HTTPException(
            status_code=403,
            detail="Access denied."
        )

    return db.query(Fine).all()


@router.get("/my", response_model=list[FineResponse])
def get_my_fines(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    return db.query(Fine).filter(
        Fine.user_id == current_user.user_id
    ).all()


@router.put("/pay/{fine_id}")
def pay_fine(
    fine_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    fine = db.query(Fine).filter(
        Fine.fine_id == fine_id
    ).first()

    if not fine:
        raise HTTPException(
            status_code=404,
            detail="Fine not found."
        )

    fine.payment_status = "Paid"

    db.commit()

    return {
        "message": "Fine marked as paid."
    }
