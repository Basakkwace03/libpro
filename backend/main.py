from fastapi import FastAPI
from database import Base, engine

from models import user, book, borrow
from routes import auth, books, borrow as borrow_routes, reservation, fine, notification, dashboard, report
 

import models.user
import models.member
import models.book
import models.loan
import models.fine
import models.reservation
import models.notification

Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Library Pro Management System"
)
app.include_router(auth.router, prefix="/auth")
app.include_router(books.router, prefix="/books")
app.include_router(borrow_routes.router, prefix="/borrow")
app.include_router(reservation.router, prefix="/reservations")
app.include_router(fine.router, prefix="/fines")
app.include_router(notification.router, prefix="/notifications")
app.include_router(dashboard.router, prefix="/dashboard")
app.include_router(report.router, prefix="/reports")

@app.get("/")
def home():

    return {
        "message": "Library Pro API is running"
    }

