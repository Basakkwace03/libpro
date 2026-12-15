from sqlalchemy import Column, Integer, String
from database import Base
from sqlalchemy.orm import relationship

class User(Base):

    __tablename__ = "users"


    user_id = Column(
        Integer,
        primary_key=True,
        index=True
    )


    full_name = Column(
        String(100),
        nullable=False
    )


    email = Column(
        String(100),
        unique=True,
        nullable=False
    )


    password_hash = Column(
        String(255),
        nullable=False
    )


    role = Column(
        String(20),
        default="MEMBER"
    )
    
    borrows = relationship(
        "Borrow",
        back_populates="user"
    )
    
    reservations = relationship(
         "Reservation",
         back_populates="user"
    )
    fines = relationship(
         "Fine",
         back_populates="user"
    )
    notification = relationship(
        "Notification",
        back_populates="user"
    )