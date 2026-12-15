from pydantic import BaseModel


class BookCreate(BaseModel):

    title: str
    author: str
    isbn: str
    total_copies: int



class BookResponse(BaseModel):

    book_id: int
    title: str
    author: str
    isbn: str
    total_copies: int
    available_copies: int
    is_active: bool


    class Config:
        from_attributes = True
