from datetime import datetime, timedelta
from typing import Optional
 
from sqlalchemy.orm import Session
 
from models.user import User
from models.user_status_log import UserStatusLog
from services.audit_service import create_audit_log
from services.system_settings_service import get_integer_setting, seed_default_settings
 
 
_last_sweep_at: Optional[datetime] = None
_SWEEP_INTERVAL = timedelta(hours=1)
_ACTIVITY_WRITE_INTERVAL = timedelta(minutes=15)
 
 
def touch_user_activity(
    db: Session,
    user: User,
    activity_time: Optional[datetime] = None,
) -> bool:
    """Refresh last activity at most once every fifteen minutes."""
 
    now = activity_time or datetime.utcnow()
 
    if (
        user.last_activity_at is None
        or now - user.last_activity_at >= _ACTIVITY_WRITE_INTERVAL
    ):
        user.last_activity_at = now
        db.flush()
        return True
 
    return False
 
 
def mark_user_reactivated(user: User, now: Optional[datetime] = None) -> None:
    """Reset automatic-deactivation metadata after authorized reactivation."""
 
    current_time = now or datetime.utcnow()
    user.automatically_deactivated = False
    user.deactivation_reason = None
    user.last_activity_at = current_time
 
 
def run_inactivity_sweep_if_due(
    db: Session,
    *,
    force: bool = False,
    triggered_by=None,
) -> int:
    """
    Deactivate inactive non-administrator accounts.
 
    The check runs at application startup, login, protected requests, and
    through the manual User Management endpoint. A one-hour guard avoids
    repeating the full query on every request.
    """
 
    global _last_sweep_at
 
    now = datetime.utcnow()
 
    if (
        not force
        and _last_sweep_at is not None
        and now - _last_sweep_at < _SWEEP_INTERVAL
    ):
        return 0
 
    seed_default_settings(db)
    inactivity_days = get_integer_setting(db, "account_inactivity_days")
    cutoff = now - timedelta(days=inactivity_days)
 
    candidates = (
        db.query(User)
        .filter(
            User.is_active.is_(True),
            User.role.notin_(["ADMIN", "ADMINISTRATOR"]),
            User.last_activity_at.is_not(None),
            User.last_activity_at < cutoff,
        )
        .all()
    )
 
    for user in candidates:
        reason = (
            f"Automatically deactivated after {inactivity_days} days "
            "without recorded activity."
        )
 
        user.is_active = False
        user.status_changed_at = now
        user.status_changed_by = None
        user.automatically_deactivated = True
        user.deactivation_reason = reason
 
        db.add(
            UserStatusLog(
                target_user_id=user.user_id,
                performed_by=None,
                action="Automatically Deactivated",
                reason=reason,
                created_at=now,
            )
        )
 
        create_audit_log(
            db,
            actor_role="SYSTEM",
            action="AUTO_DEACTIVATE",
            module="User Management",
            record_type="User",
            record_id=user.user_id,
            description=f"Automatically deactivated {user.email}.",
            previous_data={"is_active": True},
            new_data={
                "is_active": False,
                "automatically_deactivated": True,
            },
            reason=reason,
        )
 
    _last_sweep_at = now
    db.flush()
    return len(candidates)
