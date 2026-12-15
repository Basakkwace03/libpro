from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.book import Book
from models.user import User
from models.borrow import Borrow
from models.reservation import Reservation
from models.fine import Fine

from schemas.dashboard_schema import DashboardResponse

from routes.auth import get_current_user


router = APIRouter(
    tags=["Dashboard"]
)


@router.get("/", response_model=DashboardResponse)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    if current_user.role != "librarian":
        raise HTTPException(
            status_code=403,
            detail="Only librarians can access the dashboard."
        )

    total_books = db.query(Book).count()

    available_books = db.query(Book).filter(
        Book.available_copies > 0
    ).count()

    borrowed_books = db.query(Borrow).count()

    registered_users = db.query(User).count()

    active_reservations = db.query(Reservation).filter(
        Reservation.status == "Pending"
    ).count()

    unpaid_fines = db.query(Fine).filter(
        Fine.payment_status == "Unpaid"
    ).count()

    return DashboardResponse(
        total_books=total_books,
        available_books=available_books,
        borrowed_books=borrowed_books,
        registered_users=registered_users,
        active_reservations=active_reservations,
        unpaid_fines=unpaid_fines
    )
