from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from models.reservation import Reservation
from models.book import Book
from schemas.reservation_schema import (
    ReservationCreate,
    ReservationResponse
)

from routes.auth import get_current_user


router = APIRouter(
    tags=["Reservations"]
)
