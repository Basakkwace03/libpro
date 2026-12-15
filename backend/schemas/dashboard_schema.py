from pydantic import BaseModel


class DashboardResponse(BaseModel):
    total_books: int
    available_books: int
    borrowed_books: int
    registered_users: int
    active_reservations: int
    unpaid_fines: int
