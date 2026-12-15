"""Library Pro Management System shared constants."""


class UserRole:
    ADMIN = "ADMIN"
    LIBRARIAN = "LIBRARIAN"
    MEMBER = "MEMBER"


class BorrowRequestStatus:
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class BorrowStatus:
    BORROWED = "Borrowed"
    RETURNED = "Returned"
    OVERDUE = "Overdue"


class ReturnRequestStatus:
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class ReservationStatus:
    PENDING = "Pending"
    READY_FOR_PICKUP = "Ready for Pickup"
    FULFILLED = "Fulfilled"
    CANCELLED = "Cancelled"
    EXPIRED = "Expired"


class FineStatus:
    UNPAID = "Unpaid"
    PAID = "Paid"
    WAIVED = "Waived"
    WITHDRAWN = "Withdrawn"


class NotificationType:
    BORROW_REQUEST = "Borrow Request"
    RETURN_REQUEST = "Return Request"
    RESERVATION = "Reservation"
    FINE = "Fine"
    BOOK = "Book"
    ACCOUNT = "Account"
    GENERAL = "General"


class NotificationStatus:
    UNREAD = "Unread"
    READ = "Read"


class BookCopyStatus:
    AVAILABLE = "Available"
    BORROWED = "Borrowed"
    RESERVED = "Reserved"
    LOST = "Lost"
    DAMAGED = "Damaged"
    UNDER_REPAIR = "Under Repair"
    WITHDRAWN = "Withdrawn"

    ALL = {
        AVAILABLE,
        BORROWED,
        RESERVED,
        LOST,
        DAMAGED,
        UNDER_REPAIR,
        WITHDRAWN,
    }

    CIRCULATION_MANAGED = {
        BORROWED,
        RESERVED,
    }


class BookCopyCondition:
    NEW = "New"
    GOOD = "Good"
    FAIR = "Fair"
    POOR = "Poor"
    DAMAGED = "Damaged"

    ALL = {NEW, GOOD, FAIR, POOR, DAMAGED}


class LibrarySettings:
    DEFAULT_BORROW_DAYS = 14
    RESERVATION_PICKUP_DAYS = 3
    FINE_PER_DAY = 100

