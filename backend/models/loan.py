from sqlalchemy import Column, Integer, Date, String, ForeignKey

from database import Base


class Loan(Base):

    __tablename__ = "loans"


    loan_id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    member_id = Column(
        Integer,
        ForeignKey("members.member_id")
    )


    book_id = Column(
        Integer,
        ForeignKey("books.book_id")
    )


    borrow_date = Column(
        Date
    )


    due_date = Column(
        Date
    )


    return_date = Column(
        Date
    )


    status = Column(
        String(20),
        default="Borrowed"
    )
