from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class Member(Base):

    __tablename__ = "members"


    member_id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    user_id = Column(
        Integer,
        ForeignKey("users.user_id")
    )


    phone = Column(
        String(20)
    )


    membership_date = Column(
        Date
    )


    status = Column(
        String(20),
        default="Active"
    )


    user = relationship(
        "User"
    )
