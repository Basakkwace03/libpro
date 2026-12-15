from collections import defaultdict
from datetime import date, timedelta
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from core.constants import NotificationType, ReservationStatus
from models.book import Book
from models.reservation import Reservation
from services.audit_service import create_audit_log
from services.book_copy_service import (
    release_copy,
    reserve_available_copy,
    synchronize_book_inventory,
)
from services.notification_service import create_internal_notification
from services.system_settings_service import get_integer_setting, seed_default_settings


ACTIVE_RESERVATION_STATUSES = (
    ReservationStatus.PENDING,
    ReservationStatus.READY_FOR_PICKUP,
)


def _append_remarks(existing_remarks: Optional[str], new_remarks: str) -> str:
    if existing_remarks and existing_remarks.strip():
        return f"{existing_remarks.strip()} | {new_remarks}"
    return new_remarks


def get_member_queue_position(
    db: Session,
    reservation: Reservation,
) -> Optional[int]:
    if reservation.status == ReservationStatus.READY_FOR_PICKUP:
        return 0
    if reservation.status != ReservationStatus.PENDING:
        return None

    older_pending_count = (
        db.query(Reservation)
        .filter(
            Reservation.book_id == reservation.book_id,
            Reservation.status == ReservationStatus.PENDING,
            (
                (Reservation.reservation_date < reservation.reservation_date)
                | (
                    (Reservation.reservation_date == reservation.reservation_date)
                    & (Reservation.reservation_id < reservation.reservation_id)
                )
            ),
        )
        .count()
    )
    return older_pending_count + 1


def attach_queue_positions(
    reservations: Iterable[Reservation],
) -> list[Reservation]:
    reservation_list = list(reservations)
    pending_by_book: dict[int, list[Reservation]] = defaultdict(list)

    for reservation in reservation_list:
        if reservation.status == ReservationStatus.PENDING:
            pending_by_book[reservation.book_id].append(reservation)
        elif reservation.status == ReservationStatus.READY_FOR_PICKUP:
            reservation.queue_position = 0
        else:
            reservation.queue_position = None

    for pending_reservations in pending_by_book.values():
        pending_reservations.sort(
            key=lambda item: (item.reservation_date, item.reservation_id)
        )
        for position, reservation in enumerate(pending_reservations, start=1):
            reservation.queue_position = position

    return reservation_list


def promote_waiting_reservations(
    db: Session,
    book_id: int,
    current_date: Optional[date] = None,
) -> list[Reservation]:
    """Reserve individual available copies in first-come, first-served order."""
    today = current_date or date.today()
    book = db.query(Book).filter(Book.book_id == book_id).first()
    if not book or not book.is_active:
        return []

    seed_default_settings(db)
    collection_days = get_integer_setting(db, "reservation_collection_days")
    promoted: list[Reservation] = []

    while True:
        next_reservation = (
            db.query(Reservation)
            .filter(
                Reservation.book_id == book_id,
                Reservation.status == ReservationStatus.PENDING,
            )
            .order_by(
                Reservation.reservation_date.asc(),
                Reservation.reservation_id.asc(),
            )
            .first()
        )
        if not next_reservation:
            break

        copy = reserve_available_copy(db, book_id)
        if not copy:
            break

        next_reservation.copy_id = copy.copy_id
        next_reservation.status = ReservationStatus.READY_FOR_PICKUP
        next_reservation.ready_date = today
        next_reservation.expiry_date = today + timedelta(days=collection_days)
        next_reservation.remarks = _append_remarks(
            next_reservation.remarks,
            "Automatically promoted from the reservation queue.",
        )

        create_internal_notification(
            db=db,
            user_id=next_reservation.member_id,
            title="Reserved Book Ready",
            message=(
                f"'{book.title}' is ready for collection. Copy barcode: "
                f"{copy.barcode}. Collect it on or before "
                f"{next_reservation.expiry_date}."
            ),
            notification_type=NotificationType.RESERVATION,
        )
        create_audit_log(
            db,
            actor_role="SYSTEM",
            action="RESERVATION_PROMOTED",
            module="Reservations",
            record_type="Reservation",
            record_id=next_reservation.reservation_id,
            description="Promoted the next reservation to Ready for Pickup.",
            previous_data={"status": ReservationStatus.PENDING},
            new_data={
                "status": ReservationStatus.READY_FOR_PICKUP,
                "copy_id": copy.copy_id,
                "barcode": copy.barcode,
                "expiry_date": next_reservation.expiry_date,
            },
        )
        promoted.append(next_reservation)
        db.flush()

    synchronize_book_inventory(db, book_id)
    return promoted


def expire_ready_reservations(
    db: Session,
    current_date: Optional[date] = None,
    book_id: Optional[int] = None,
) -> list[Reservation]:
    today = current_date or date.today()
    query = db.query(Reservation).filter(
        Reservation.status == ReservationStatus.READY_FOR_PICKUP,
        Reservation.expiry_date.is_not(None),
        Reservation.expiry_date < today,
    )
    if book_id is not None:
        query = query.filter(Reservation.book_id == book_id)

    expired_reservations = query.all()
    affected_book_ids: set[int] = set()

    for reservation in expired_reservations:
        previous_status = reservation.status
        released_copy_id = reservation.copy_id
        release_copy(db, reservation.copy_id)
        reservation.copy_id = None
        reservation.status = ReservationStatus.EXPIRED
        reservation.remarks = _append_remarks(
            reservation.remarks,
            "Automatically expired after the collection deadline.",
        )

        create_internal_notification(
            db=db,
            user_id=reservation.member_id,
            title="Reservation Expired",
            message=(
                f"Your reservation for Book ID {reservation.book_id} expired "
                "because it was not collected before the deadline."
            ),
            notification_type=NotificationType.RESERVATION,
        )
        create_audit_log(
            db,
            actor_role="SYSTEM",
            action="RESERVATION_EXPIRED",
            module="Reservations",
            record_type="Reservation",
            record_id=reservation.reservation_id,
            description="Automatically expired a ready reservation.",
            previous_data={
                "status": previous_status,
                "copy_id": released_copy_id,
            },
            new_data={
                "status": ReservationStatus.EXPIRED,
                "copy_id": None,
            },
        )
        affected_book_ids.add(reservation.book_id)

    db.flush()
    for affected_book_id in affected_book_ids:
        promote_waiting_reservations(db, affected_book_id, today)

    return expired_reservations


def synchronize_reservation_queues(
    db: Session,
    current_date: Optional[date] = None,
) -> None:
    today = current_date or date.today()
    expire_ready_reservations(db, today)

    waiting_book_ids = {
        row[0]
        for row in (
            db.query(Reservation.book_id)
            .filter(Reservation.status == ReservationStatus.PENDING)
            .distinct()
            .all()
        )
    }
    for waiting_book_id in waiting_book_ids:
        promote_waiting_reservations(db, waiting_book_id, today)


def cancel_active_reservation(
    db: Session,
    reservation: Reservation,
    current_date: Optional[date] = None,
) -> None:
    today = current_date or date.today()
    if reservation.status not in ACTIVE_RESERVATION_STATUSES:
        raise ValueError("Only pending or ready reservations can be cancelled.")

    released_copy = reservation.status == ReservationStatus.READY_FOR_PICKUP
    previous_status = reservation.status
    previous_copy_id = reservation.copy_id

    if released_copy:
        release_copy(db, reservation.copy_id)
        reservation.copy_id = None

    reservation.status = ReservationStatus.CANCELLED
    reservation.remarks = _append_remarks(
        reservation.remarks,
        "Cancelled by the member.",
    )

    create_internal_notification(
        db=db,
        user_id=reservation.member_id,
        title="Reservation Cancelled",
        message=(
            f"Your reservation for Book ID {reservation.book_id} "
            "has been cancelled."
        ),
        notification_type=NotificationType.RESERVATION,
    )
    create_audit_log(
        db,
        actor_user_id=reservation.member_id,
        actor_role="MEMBER",
        action="RESERVATION_CANCELLED",
        module="Reservations",
        record_type="Reservation",
        record_id=reservation.reservation_id,
        description="Member cancelled an active reservation.",
        previous_data={
            "status": previous_status,
            "copy_id": previous_copy_id,
        },
        new_data={
            "status": ReservationStatus.CANCELLED,
            "copy_id": None,
        },
    )
    db.flush()

    if released_copy:
        promote_waiting_reservations(db, reservation.book_id, today)

