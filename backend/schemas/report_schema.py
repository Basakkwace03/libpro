from pydantic import BaseModel


class ReportResponse(BaseModel):
    total_books: int
    available_books: int
    borrowed_books: int
    registered_users: int
    active_reservations: int
    unpaid_fines: int
    total_unpaid_fine_amount: float
