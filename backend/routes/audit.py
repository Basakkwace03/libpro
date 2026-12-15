from datetime import date, datetime, time
 
from fastapi import APIRouter, Depends, Query
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from database import get_db
from models.audit_log import AuditLog
from models.user import User
from schemas.audit_schema import AuditListItemResponse, AuditSummaryResponse
 
 
router = APIRouter(prefix="/audit", tags=["Audit Centre"])
ADMIN_ROLES = ("ADMIN", "ADMINISTRATOR")
 
 
@router.get("/", response_model=list[AuditListItemResponse])
def list_audit_logs(
    actor: str | None = None,
    actor_role: str | None = None,
    action: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(default=200, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ADMIN_ROLES)),
):
    query = (
        db.query(AuditLog, User)
        .outerjoin(User, AuditLog.actor_user_id == User.user_id)
    )
 
    if actor:
        search_value = f"%{actor.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(search_value),
                User.email.ilike(search_value),
                cast(AuditLog.actor_user_id, String).ilike(search_value),
                AuditLog.actor_role.ilike(search_value),
            )
        )
 
    if actor_role:
        query = query.filter(
            AuditLog.actor_role == actor_role.strip().upper()
        )
 
    if action:
        query = query.filter(
            AuditLog.action.ilike(f"%{action.strip()}%")
        )
 
    if date_from:
        query = query.filter(
            AuditLog.created_at >= datetime.combine(date_from, time.min)
        )
 
    if date_to:
        query = query.filter(
            AuditLog.created_at <= datetime.combine(date_to, time.max)
        )
 
    rows = (
        query.order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
 
    return [
        {
            "created_at": log.created_at,
            "actor": (
                user.full_name
                if user
                else "System"
            ),
            "actor_role": log.actor_role,
            "action": log.action,
        }
        for log, user in rows
    ]
 
 
@router.get("/summary", response_model=AuditSummaryResponse)
def audit_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(*ADMIN_ROLES)),
):
    query = db.query(AuditLog)
 
    def count_role(role: str) -> int:
        return query.filter(AuditLog.actor_role == role).count()
 
    return AuditSummaryResponse(
        total_actions=query.count(),
        system_actions=count_role("SYSTEM"),
        administrator_actions=(
            count_role("ADMIN") + count_role("ADMINISTRATOR")
        ),
        librarian_actions=count_role("LIBRARIAN"),
        member_actions=count_role("MEMBER"),
    )
