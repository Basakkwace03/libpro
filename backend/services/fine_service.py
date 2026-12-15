from datetime import date
from typing import Optional
 
from sqlalchemy.orm import Session
 
from core.constants import FineStatus, NotificationType
from models.borrow import Borrow
from models.fine import Fine
from services.audit_service import create_audit_log
from services.fine_calculator import calculate_fine_amount, calculate_overdue_days
from services.notification_service import create_internal_notification
from services.system_settings_service import get_decimal_setting
 
 
FINAL_FINE_STATUSES = {
    FineStatus.PAID,
    FineStatus.WAIVED,
    FineStatus.WITHDRAWN,
}
 
 
def get_fine_by_borrow_id(
    db: Session,
    borrow_id: int,
) -> Optional[Fine]:
    return (
        db.query(Fine)
        .filter(Fine.borrow_id == borrow_id)
        .first()
    )
 
 
def create_or_update_overdue_fine(
    db: Session,
    borrow: Borrow,
    calculation_date: Optional[date] = None,
    evaluation_date: Optional[date] = None,
) -> Optional[Fine]:
    """Create or update the automatic fine for one overdue transaction."""
 
    effective_date = (
        borrow.return_date
        or calculation_date
        or evaluation_date
        or date.today()
    )
 
    overdue_days = calculate_overdue_days(
        borrow.due_date,
        effective_date,
    )
 
    existing_fine = get_fine_by_borrow_id(
        db=db,
        borrow_id=borrow.borrow_id,
    )
 
    if overdue_days <= 0:
        return existing_fine
 
    if existing_fine and existing_fine.status in FINAL_FINE_STATUSES:
        return existing_fine
 
    daily_rate = get_decimal_setting(
        db=db,
        setting_key="daily_overdue_fine_rate",
    )
 
    fine_amount = calculate_fine_amount(
        overdue_days=overdue_days,
        daily_rate=daily_rate,
    )
 
    if existing_fine is None:
        fine = Fine(
            borrow_id=borrow.borrow_id,
            user_id=borrow.user_id,
            amount=float(fine_amount),
            overdue_days=overdue_days,
            daily_rate=float(daily_rate),
            issued_date=date.today(),
            status=FineStatus.UNPAID,
            remarks=(
                "Automatically calculated for "
                f"{overdue_days} overdue day(s) at "
                f"{daily_rate} per day."
            ),
        )
        db.add(fine)
        db.flush()
 
        create_internal_notification(
            db=db,
            user_id=borrow.user_id,
            title="Overdue Fine Created",
            message=(
                f"Fine #{fine.fine_id} was created for Borrow "
                f"#{borrow.borrow_id}. Amount: {fine.amount}."
            ),
            notification_type=NotificationType.FINE,
        )

        create_audit_log(
            db,
            actor_role="SYSTEM",
            action="FINE_CREATED_AUTOMATICALLY",
            module="Fines",
            record_type="Fine",
            record_id=fine.fine_id,
            description=(
                f"Automatically created fine {fine.fine_id} "
                f"for borrow transaction {borrow.borrow_id}."
            ),
            new_data={
                "amount": fine.amount,
                "overdue_days": fine.overdue_days,
                "daily_rate": fine.daily_rate,
                "status": fine.status,
            },
        )
        return fine
 
    previous_amount = existing_fine.amount
    previous_days = existing_fine.overdue_days
    previous_rate = existing_fine.daily_rate
 
    existing_fine.amount = float(fine_amount)
    existing_fine.overdue_days = overdue_days
    existing_fine.daily_rate = float(daily_rate)
    existing_fine.status = FineStatus.UNPAID
    existing_fine.remarks = (
        "Automatically calculated for "
        f"{overdue_days} overdue day(s) at "
        f"{daily_rate} per day."
    )
 
    changed = (
        previous_amount != existing_fine.amount
        or previous_days != existing_fine.overdue_days
        or previous_rate != existing_fine.daily_rate
    )
 
    if changed:
        create_audit_log(
            db,
            actor_role="SYSTEM",
            action="FINE_RECALCULATED",
            module="Fines",
            record_type="Fine",
            record_id=existing_fine.fine_id,
            description=(
                f"Recalculated fine {existing_fine.fine_id} "
                f"for borrow transaction {borrow.borrow_id}."
            ),
            previous_data={
                "amount": previous_amount,
                "overdue_days": previous_days,
                "daily_rate": previous_rate,
            },
            new_data={
                "amount": existing_fine.amount,
                "overdue_days": existing_fine.overdue_days,
                "daily_rate": existing_fine.daily_rate,
            },
        )
 
    db.flush()
    return existing_fine
 
 
def sync_open_overdue_fines(
    db: Session,
    calculation_date: Optional[date] = None,
    evaluation_date: Optional[date] = None,
) -> int:
    check_date = calculation_date or evaluation_date or date.today()
 
    overdue_borrows = (
        db.query(Borrow)
        .filter(
            Borrow.return_date.is_(None),
            Borrow.due_date < check_date,
        )
        .all()
    )
 
    updated_count = 0
    for borrow in overdue_borrows:
        fine = create_or_update_overdue_fine(
            db=db,
            borrow=borrow,
            calculation_date=check_date,
        )
        if fine is not None:
            updated_count += 1
 
    return updated_count
 
 
def update_active_overdue_fines(
    db: Session,
    calculation_date: Optional[date] = None,
) -> int:
    return sync_open_overdue_fines(
        db=db,
        calculation_date=calculation_date,
    )

