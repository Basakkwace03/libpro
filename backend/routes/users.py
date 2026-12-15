from datetime import datetime
 
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from auth.hashing import hash_password
from database import get_db
from models.user import User
from models.user_status_log import UserStatusLog
from schemas.user_schema import (
    UserResponse,
    UserStatusChange,
    UserStatusLogResponse,
    UserUpdate,
)
from services.account_inactivity_service import (
    mark_user_reactivated,
    run_inactivity_sweep_if_due,
)
from services.audit_service import create_audit_log, snapshot_fields
 
 
router = APIRouter(prefix="/users", tags=["User Management"])
MANAGEMENT_ROLES = ("ADMIN", "ADMINISTRATOR", "LIBRARIAN")
USER_AUDIT_FIELDS = (
    "user_id",
    "full_name",
    "email",
    "role",
    "is_active",
    "last_login_at",
    "last_activity_at",
    "automatically_deactivated",
    "deactivation_reason",
)
 
 
def _normalized_role(user: User) -> str:
    return str(user.role or "").upper()
 
 
def _get_user_or_404(db: Session, user_id: int) -> User:
    user = db.query(User).filter(User.user_id == user_id).first()
 
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
 
    return user
 
 
def _ensure_user_is_visible(current_user: User, target_user: User) -> None:
    current_role = _normalized_role(current_user)
    target_role = _normalized_role(target_user)
 
    if current_role in {"ADMIN", "ADMINISTRATOR"}:
        return
 
    if current_role == "LIBRARIAN" and target_role == "MEMBER":
        return
 
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not allowed to view this account.",
    )
 
 
def _ensure_status_change_is_allowed(
    current_user: User,
    target_user: User,
) -> None:
    _ensure_user_is_visible(current_user, target_user)
 
    if target_user.user_id == current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot activate or deactivate your own account.",
        )
 
    if _normalized_role(target_user) in {"ADMIN", "ADMINISTRATOR"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts cannot be changed here.",
        )
 
    if (
        _normalized_role(current_user) == "LIBRARIAN"
        and _normalized_role(target_user) != "MEMBER"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Librarians can activate or deactivate member accounts only.",
        )
 
 
def _ensure_update_is_allowed(
    current_user: User,
    target_user: User,
    requested_role: str | None,
) -> None:
    _ensure_user_is_visible(current_user, target_user)
    current_role = _normalized_role(current_user)
    target_role = _normalized_role(target_user)
 
    if target_role in {"ADMIN", "ADMINISTRATOR"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts cannot be edited from User Management.",
        )
 
    if current_role == "LIBRARIAN":
        if target_role != "MEMBER":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Librarians can edit member accounts only.",
            )
 
        if requested_role and requested_role != "MEMBER":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Librarians cannot change a member's role.",
            )
 
 
def _change_user_status(
    db: Session,
    current_user: User,
    target_user: User,
    make_active: bool,
    reason: str | None,
) -> User:
    _ensure_status_change_is_allowed(current_user, target_user)
 
    if target_user.is_active is make_active:
        state = "active" if make_active else "inactive"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This account is already {state}.",
        )
 
    previous = snapshot_fields(target_user, USER_AUDIT_FIELDS)
    now = datetime.utcnow()
    action = "Activated" if make_active else "Deactivated"
 
    target_user.is_active = make_active
    target_user.status_changed_at = now
    target_user.status_changed_by = current_user.user_id
 
    if make_active:
        mark_user_reactivated(target_user, now)
    else:
        target_user.automatically_deactivated = False
        target_user.deactivation_reason = reason or "Manually deactivated."
 
    db.add(
        UserStatusLog(
            target_user_id=target_user.user_id,
            performed_by=current_user.user_id,
            action=action,
            reason=reason,
            created_at=now,
        )
    )
 
    create_audit_log(
        db,
        actor=current_user,
        action=action.upper(),
        module="User Management",
        record_type="User",
        record_id=target_user.user_id,
        description=f"{action} account {target_user.email}.",
        previous_data=previous,
        new_data=snapshot_fields(target_user, USER_AUDIT_FIELDS),
        reason=reason,
    )
 
    try:
        db.commit()
        db.refresh(target_user)
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The account status could not be changed.",
        ) from error
 
    return target_user
 
 
@router.post("/inactivity/run")
def run_inactivity_deactivation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    count = run_inactivity_sweep_if_due(
        db,
        force=True,
        triggered_by=current_user,
    )
 
    create_audit_log(
        db,
        actor=current_user,
        action="INACTIVITY_SWEEP",
        module="User Management",
        record_type="User",
        description=f"Ran inactivity sweep; {count} account(s) deactivated.",
        new_data={"deactivated_count": count},
    )
 
    db.commit()
 
    return {
        "message": "Inactivity check completed.",
        "deactivated_count": count,
    }
 
 
@router.get("/", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    query = db.query(User)
 
    if _normalized_role(current_user) == "LIBRARIAN":
        query = query.filter(User.role == "MEMBER")
 
    return query.order_by(User.user_id.asc()).all()
 
 
@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    target_user = _get_user_or_404(db, user_id)
    _ensure_user_is_visible(current_user, target_user)
    return target_user
 
 
@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    target_user = _get_user_or_404(db, user_id)
    _ensure_update_is_allowed(current_user, target_user, user_data.role)
    previous = snapshot_fields(target_user, USER_AUDIT_FIELDS)
 
    if user_data.email and user_data.email != target_user.email:
        email_owner = (
            db.query(User)
            .filter(
                User.email == user_data.email,
                User.user_id != target_user.user_id,
            )
            .first()
        )
 
        if email_owner:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already belongs to another account.",
            )
 
    if user_data.full_name is not None:
        target_user.full_name = user_data.full_name
    if user_data.email is not None:
        target_user.email = str(user_data.email)
    if user_data.password is not None:
        target_user.password_hash = hash_password(user_data.password)
    if user_data.role is not None:
        target_user.role = user_data.role
 
    create_audit_log(
        db,
        actor=current_user,
        action="USER_UPDATED",
        module="User Management",
        record_type="User",
        record_id=target_user.user_id,
        description=f"Updated account {target_user.email}.",
        previous_data=previous,
        new_data=snapshot_fields(target_user, USER_AUDIT_FIELDS),
    )
 
    try:
        db.commit()
        db.refresh(target_user)
    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The user account could not be updated.",
        ) from error
 
    return target_user
 
 
@router.put("/{user_id}/activate", response_model=UserResponse)
def activate_user(
    user_id: int,
    status_data: UserStatusChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    return _change_user_status(
        db,
        current_user,
        _get_user_or_404(db, user_id),
        True,
        status_data.reason,
    )
 
 
@router.put("/{user_id}/deactivate", response_model=UserResponse)
def deactivate_user(
    user_id: int,
    status_data: UserStatusChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    return _change_user_status(
        db,
        current_user,
        _get_user_or_404(db, user_id),
        False,
        status_data.reason,
    )
 
 
@router.get(
    "/{user_id}/status-history",
    response_model=list[UserStatusLogResponse],
)
def get_user_status_history(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*MANAGEMENT_ROLES)),
):
    target_user = _get_user_or_404(db, user_id)
    _ensure_user_is_visible(current_user, target_user)
 
    return (
        db.query(UserStatusLog)
        .filter(UserStatusLog.target_user_id == user_id)
        .order_by(UserStatusLog.created_at.desc())
        .all()
    )
