from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session


from database import get_db
from models.book import Book
from schemas.book_schema import BookCreate, BookResponse

from routes.auth import get_current_user


router = APIRouter(
    prefix="/books",
    tags=["Books"]
)


@router.post("/", response_model=BookResponse)
def add_book(
    book: BookCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    if current_user.role !="librarian":
        raise HTTPException(
            status_code=403,
            detail="only librarians can add books"
        )

    new_book = Book(
        title=book.title,
        author=book.author,
        isbn=book.isbn,
        total_copies=book.total_copies,
        available_copies=book.total_copies
    )


    db.add(new_book)
    db.commit()
    db.refresh(new_book)


    return new_book



@router.get("/", response_model=list[BookResponse])
def get_books(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    books = db.query(Book).all()

    return books



@router.get("/{book_id}", response_model=BookResponse)
def get_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    book = db.query(Book).filter(
        Book.book_id == book_id
    ).first()


    if book is None:
        raise HTTPException(
            status_code=404,
            detail="Book not found"
        )


    return book

