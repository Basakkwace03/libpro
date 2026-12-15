from collections import OrderedDict
from datetime import date, datetime
from typing import Any
 
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
 
from models.audit_log import AuditLog
from models.book import Book
from models.borrow import Borrow
from models.fine import Fine
from models.reservation import Reservation
from models.trash_record import TrashRecord
from models.user import User
from schemas.report_schema import ReportRequest
 
 
REPORT_DEFINITIONS = {
    "inventory": {
        "label": "Book Inventory",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("book_id", "Book ID"),
            ("title", "Title"),
            ("author", "Author"),
            ("isbn", "ISBN"),
            ("publisher", "Publisher"),
            ("publication_year", "Publication Year"),
            ("category", "Category"),
            ("location", "Location"),
            ("total_copies", "Total Copies"),
            ("available_copies", "Available Copies"),
            ("status", "Status"),
        ]),
        "default_columns": [
            "book_id", "title", "author", "isbn", "category",
            "location", "total_copies", "available_copies", "status",
        ],
        "default_sort": "title",
        "date_field": None,
    },
    "borrows": {
        "label": "Borrow Transactions",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("borrow_id", "Borrow ID"),
            ("member_id", "Member ID"),
            ("member_name", "Member"),
            ("book_id", "Book ID"),
            ("book_title", "Book"),
            ("category", "Category"),
            ("processed_by", "Processed By"),
            ("borrow_date", "Borrow Date"),
            ("due_date", "Due Date"),
            ("return_date", "Return Date"),
            ("status", "Status"),
        ]),
        "default_columns": [
            "borrow_id", "member_name", "book_title", "borrow_date",
            "due_date", "return_date", "status",
        ],
        "default_sort": "borrow_date",
        "date_field": "borrow_date",
    },
    "returns": {
        "label": "Returned Books",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("borrow_id", "Borrow ID"),
            ("member_id", "Member ID"),
            ("member_name", "Member"),
            ("book_id", "Book ID"),
            ("book_title", "Book"),
            ("category", "Category"),
            ("borrow_date", "Borrow Date"),
            ("due_date", "Due Date"),
            ("return_date", "Return Date"),
            ("status", "Status"),
        ]),
        "default_columns": [
            "borrow_id", "member_name", "book_title", "borrow_date",
            "due_date", "return_date", "status",
        ],
        "default_sort": "return_date",
        "date_field": "return_date",
    },
    "reservations": {
        "label": "Reservation Activity",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("reservation_id", "Reservation ID"),
            ("member_id", "Member ID"),
            ("member_name", "Member"),
            ("book_id", "Book ID"),
            ("book_title", "Book"),
            ("category", "Category"),
            ("reservation_date", "Reservation Date"),
            ("ready_date", "Ready Date"),
            ("expiry_date", "Expiry Date"),
            ("collected_date", "Collected Date"),
            ("status", "Status"),
            ("remarks", "Remarks"),
        ]),
        "default_columns": [
            "reservation_id", "member_name", "book_title",
            "reservation_date", "ready_date", "expiry_date", "status",
        ],
        "default_sort": "reservation_date",
        "date_field": "reservation_date",
    },
    "fines": {
        "label": "Fine Records",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("fine_id", "Fine ID"),
            ("borrow_id", "Borrow ID"),
            ("member_id", "Member ID"),
            ("member_name", "Member"),
            ("amount", "Amount"),
            ("daily_rate", "Daily Rate"),
            ("overdue_days", "Overdue Days"),
            ("issued_date", "Issued Date"),
            ("paid_date", "Paid Date"),
            ("withdrawn_date", "Withdrawn Date"),
            ("status", "Status"),
            ("remarks", "Remarks"),
            ("withdrawal_reason", "Withdrawal Reason"),
        ]),
        "default_columns": [
            "fine_id", "member_name", "amount", "overdue_days",
            "issued_date", "paid_date", "status",
        ],
        "default_sort": "issued_date",
        "date_field": "issued_date",
    },
    "members": {
        "label": "Member Accounts",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("user_id", "User ID"),
            ("full_name", "Full Name"),
            ("email", "Email"),
            ("role", "Role"),
            ("status", "Account Status"),
            ("last_login_at", "Last Login"),
            ("last_activity_at", "Last Activity"),
            ("deactivation_reason", "Deactivation Reason"),
        ]),
        "default_columns": [
            "user_id", "full_name", "email", "status",
            "last_login_at", "last_activity_at",
        ],
        "default_sort": "full_name",
        "date_field": "last_activity_at",
    },
    "trash": {
        "label": "Trash/Bin Activity",
        "roles": {"LIBRARIAN", "ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("trash_id", "Trash ID"),
            ("record_type", "Record Type"),
            ("record_id", "Record ID"),
            ("display_name", "Record"),
            ("status", "Status"),
            ("deleted_by", "Deleted By"),
            ("deleted_by_role", "Deleted By Role"),
            ("deletion_reason", "Deletion Reason"),
            ("deleted_at", "Deleted At"),
            ("restored_at", "Restored At"),
            ("purged_at", "Purged At"),
        ]),
        "default_columns": [
            "trash_id", "record_type", "display_name", "status",
            "deleted_by_role", "deletion_reason", "deleted_at",
        ],
        "default_sort": "deleted_at",
        "date_field": "deleted_at",
    },
    "audit": {
        "label": "Administrative Audit Summary",
        "roles": {"ADMIN", "ADMINISTRATOR"},
        "columns": OrderedDict([
            ("created_at", "Date and Time"),
            ("actor", "Actor"),
            ("actor_role", "Actor Role"),
            ("action", "Action"),
        ]),
        "default_columns": [
            "created_at", "actor", "actor_role", "action",
        ],
        "default_sort": "created_at",
        "date_field": "created_at",
    },
}
 
 
def normalise_role(role: str) -> str:
    return str(role or "").upper()
 
 
def get_allowed_definitions(role: str) -> list[dict[str, Any]]:
    resolved_role = normalise_role(role)
    options = []
 
    for key, definition in REPORT_DEFINITIONS.items():
        if resolved_role not in definition["roles"]:
            continue
        options.append({
            "value": key,
            "label": definition["label"],
            "columns": [
                {"key": column, "label": label}
                for column, label in definition["columns"].items()
            ],
            "default_columns": definition["default_columns"],
            "default_sort": definition["default_sort"],
        })
 
    return options
 
 
def get_definition(report_type: str, role: str) -> dict[str, Any]:
    key = str(report_type or "").strip().lower()
    definition = REPORT_DEFINITIONS.get(key)
 
    if not definition:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported report type.",
        )
 
    if normalise_role(role) not in definition["roles"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This report is not available for your role.",
        )
 
    return definition
 
 
def _inventory_rows(db: Session) -> list[dict[str, Any]]:
    books = (
        db.query(Book)
        .filter(Book.deleted_at.is_(None))
        .all()
    )
    return [{
        "book_id": book.book_id,
        "title": book.title,
        "author": book.author,
        "isbn": book.isbn,
        "publisher": book.publisher,
        "publication_year": book.publication_year,
        "category": book.category,
        "location": book.location,
        "total_copies": book.total_copies,
        "available_copies": book.available_copies,
        "status": "Active" if book.is_active else "Inactive",
    } for book in books]
 
 
def _borrow_rows(db: Session, returned_only: bool = False) -> list[dict[str, Any]]:
    query = db.query(Borrow)
    if returned_only:
        query = query.filter(Borrow.return_date.is_not(None))
 
    rows = []
    for borrow in query.all():
        rows.append({
            "borrow_id": borrow.borrow_id,
            "member_id": borrow.user_id,
            "member_name": borrow.user.full_name if borrow.user else "-",
            "book_id": borrow.book_id,
            "book_title": borrow.book.title if borrow.book else "-",
            "category": borrow.book.category if borrow.book else None,
            "processed_by": borrow.processed_by,
            "borrow_date": borrow.borrow_date,
            "due_date": borrow.due_date,
            "return_date": borrow.return_date,
            "status": borrow.status,
        })
    return rows
 
 
def _reservation_rows(db: Session) -> list[dict[str, Any]]:
    rows = []
    for reservation in db.query(Reservation).all():
        rows.append({
            "reservation_id": reservation.reservation_id,
            "member_id": reservation.member_id,
            "member_name": (
                reservation.member.full_name if reservation.member else "-"
            ),
            "book_id": reservation.book_id,
            "book_title": reservation.book.title if reservation.book else "-",
            "category": reservation.book.category if reservation.book else None,
            "reservation_date": reservation.reservation_date,
            "ready_date": reservation.ready_date,
            "expiry_date": reservation.expiry_date,
            "collected_date": reservation.collected_date,
            "status": reservation.status,
            "remarks": reservation.remarks,
        })
    return rows
 
 
def _fine_rows(db: Session) -> list[dict[str, Any]]:
    rows = []
    for fine in db.query(Fine).all():
        rows.append({
            "fine_id": fine.fine_id,
            "borrow_id": fine.borrow_id,
            "member_id": fine.user_id,
            "member_name": fine.user.full_name if fine.user else "-",
            "amount": fine.amount,
            "daily_rate": fine.daily_rate,
            "overdue_days": fine.overdue_days,
            "issued_date": fine.issued_date,
            "paid_date": fine.paid_date,
            "withdrawn_date": fine.withdrawn_date,
            "status": fine.status,
            "remarks": fine.remarks,
            "withdrawal_reason": fine.withdrawal_reason,
        })
    return rows
 
 
def _member_rows(db: Session) -> list[dict[str, Any]]:
    members = db.query(User).filter(User.role == "MEMBER").all()
    return [{
        "user_id": member.user_id,
        "full_name": member.full_name,
        "email": member.email,
        "role": member.role,
        "status": "Active" if member.is_active else "Inactive",
        "last_login_at": member.last_login_at,
        "last_activity_at": member.last_activity_at,
        "deactivation_reason": member.deactivation_reason,
    } for member in members]
 
 
def _trash_rows(db: Session, role: str) -> list[dict[str, Any]]:
    query = db.query(TrashRecord)
    if normalise_role(role) == "LIBRARIAN":
        query = query.filter(TrashRecord.record_type == "BOOK")
 
    return [{
        "trash_id": item.trash_id,
        "record_type": item.record_type,
        "record_id": item.record_id,
        "display_name": item.display_name,
        "status": item.status,
        "deleted_by": item.deleted_by,
        "deleted_by_role": item.deleted_by_role,
        "deletion_reason": item.deletion_reason,
        "deleted_at": item.deleted_at,
        "restored_at": item.restored_at,
        "purged_at": item.purged_at,
    } for item in query.all()]
 
 
def _audit_rows(db: Session) -> list[dict[str, Any]]:
    rows = (
        db.query(AuditLog, User)
        .outerjoin(User, AuditLog.actor_user_id == User.user_id)
        .all()
    )
    return [{
        "created_at": log.created_at,
        "actor": user.full_name if user else "System",
        "actor_role": log.actor_role,
        "action": log.action,
    } for log, user in rows]
 
 
def _load_rows(
    db: Session,
    report_type: str,
    role: str,
) -> list[dict[str, Any]]:
    loaders = {
        "inventory": lambda: _inventory_rows(db),
        "borrows": lambda: _borrow_rows(db),
        "returns": lambda: _borrow_rows(db, returned_only=True),
        "reservations": lambda: _reservation_rows(db),
        "fines": lambda: _fine_rows(db),
        "members": lambda: _member_rows(db),
        "trash": lambda: _trash_rows(db, role),
        "audit": lambda: _audit_rows(db),
    }
    return loaders[report_type]()
 
 
def _date_only(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return None
 
 
def _matches_text(actual, expected: str) -> bool:
    return str(actual or "").strip().lower() == expected.strip().lower()
 
 
def _apply_filters(
    rows: list[dict[str, Any]],
    request: ReportRequest,
    date_field: str | None,
) -> list[dict[str, Any]]:
    filtered = []
 
    for row in rows:
        if request.status and not _matches_text(row.get("status"), request.status):
            continue
        if request.member_id and row.get("member_id") != request.member_id:
            continue
        if request.book_id and row.get("book_id") != request.book_id:
            continue
        if request.category and not _matches_text(row.get("category"), request.category):
            continue
        if request.user_role and not _matches_text(
            row.get("role") or row.get("actor_role"),
            request.user_role,
        ):
            continue
 
        if date_field and (request.date_from or request.date_to):
            row_date = _date_only(row.get(date_field))
            if row_date is None:
                continue
            if request.date_from and row_date < request.date_from:
                continue
            if request.date_to and row_date > request.date_to:
                continue
 
        if request.search:
            keyword = request.search.lower()
            if not any(keyword in str(value or "").lower() for value in row.values()):
                continue
 
        filtered.append(row)
 
    return filtered
 
 
def _sort_rows(
    rows: list[dict[str, Any]],
    sort_by: str,
    descending: bool,
) -> list[dict[str, Any]]:
    def sort_key(row):
        value = row.get(sort_by)
        return (value is None, str(value).lower() if value is not None else "")
 
    return sorted(rows, key=sort_key, reverse=descending)
 
 
def _serialise(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value
 
 
def _serialise_row(row: dict[str, Any]) -> dict[str, Any]:
    return {key: _serialise(value) for key, value in row.items()}
 
 
def _applied_filters(request: ReportRequest) -> dict[str, Any]:
    values = {
        "date_from": request.date_from,
        "date_to": request.date_to,
        "status": request.status,
        "member_id": request.member_id,
        "book_id": request.book_id,
        "category": request.category,
        "user_role": request.user_role,
        "search": request.search,
        "sort_by": request.sort_by,
        "sort_direction": request.sort_direction,
        "group_by": request.group_by,
    }
    return {
        key: _serialise(value)
        for key, value in values.items()
        if value not in (None, "", [])
    }
 
 
def build_report(
    db: Session,
    request: ReportRequest,
    current_user: User,
) -> dict[str, Any]:
    role = normalise_role(current_user.role)
    report_type = request.report_type.lower()
    definition = get_definition(report_type, role)
    allowed_columns = list(definition["columns"].keys())
 
    selected_columns = request.columns or definition["default_columns"]
    invalid_columns = [c for c in selected_columns if c not in allowed_columns]
    if invalid_columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported report columns: {', '.join(invalid_columns)}.",
        )
 
    sort_by = request.sort_by or definition["default_sort"]
    if sort_by not in allowed_columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected sort field is not available for this report.",
        )
 
    if request.group_by and request.group_by not in allowed_columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected grouping field is not available for this report.",
        )
 
    rows = _load_rows(db, report_type, role)
    rows = _apply_filters(rows, request, definition["date_field"])
    rows = _sort_rows(
        rows,
        sort_by=sort_by,
        descending=request.sort_direction == "desc",
    )
 
    serialised_rows = [_serialise_row(row) for row in rows]
    groups = []
 
    if request.group_by:
        grouped: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
        for row in serialised_rows:
            group_value = str(row.get(request.group_by) or "Not specified")
            grouped.setdefault(group_value, []).append(row)
        groups = [
            {"value": value, "count": len(items), "records": items}
            for value, items in grouped.items()
        ]
 
    return {
        "title": definition["label"],
        "generated_at": datetime.utcnow().isoformat(),
        "generated_by": current_user.full_name,
        "generated_by_role": role,
        "columns": selected_columns,
        "column_labels": {
            key: definition["columns"][key]
            for key in selected_columns
        },
        "total_records": len(serialised_rows),
        "applied_filters": _applied_filters(request),
        "records": serialised_rows,
        "group_by": request.group_by,
        "groups": groups,
    }
