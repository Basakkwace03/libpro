from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from models.borrow import Borrow
from models.book import Book


router = APIRouter(
    prefix="/borrows",
    tags=["Borrows"]
)


@router.get("/")
def get_all_borrows(
    db: Session = Depends(get_db)
):
    return db.query(Borrow).all()



@router.post("/{book_id}")
def borrow_book(
    book_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):

    book = db.query(Book).filter(
        Book.book_id == book_id
    ).first()


    if not book:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )


    new_borrow = Borrow(
        user_id=user_id,
        book_id=book_id
    )


    db.add(new_borrow)
    db.commit()
    db.refresh(new_borrow)


    return {
        "message": "Book borrowed successfully",
        "borrow_id": new_borrow.id
    }



@router.put("/return/{borrow_id}")
def return_book(
    borrow_id: int,
    db: Session = Depends(get_db)
):

    borrow = db.query(Borrow).filter(
        Borrow.id == borrow_id
    ).first()


    if not borrow:
        raise HTTPException(
            status_code=404,
            detail="Borrow record not found"
        )


    borrow.return_date = datetime.utcnow()

    db.commit()

    return {
        "message": "Book returned successfully"
    }
