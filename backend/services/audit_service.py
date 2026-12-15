import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterable, Optional
 
from sqlalchemy.orm import Session
 
from models.audit_log import AuditLog
 
 
SENSITIVE_FIELDS = {"password", "password_hash", "access_token"}
 
 
def _json_default(value: Any):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return str(value)
 
 
def to_json_text(data: Optional[dict[str, Any]]) -> Optional[str]:
    if data is None:
        return None
 
    safe_data = {
        key: ("[REDACTED]" if key in SENSITIVE_FIELDS else value)
        for key, value in data.items()
    }
    return json.dumps(
        safe_data,
        default=_json_default,
        ensure_ascii=False,
        sort_keys=True,
    )
 
 
def snapshot_fields(instance: Any, fields: Iterable[str]) -> dict[str, Any]:
    return {
        field: getattr(instance, field, None)
        for field in fields
    }
 
 
def create_audit_log(
    db: Session,
    *,
    action: str,
    module: str,
    record_type: str,
    description: str,
    actor: Any = None,
    actor_user_id: Optional[int] = None,
    actor_role: Optional[str] = None,
    record_id: Optional[int] = None,
    previous_data: Optional[dict[str, Any]] = None,
    new_data: Optional[dict[str, Any]] = None,
    reason: Optional[str] = None,
) -> AuditLog:
    """Create an immutable audit entry without committing the transaction."""
 
    resolved_actor_user_id = actor_user_id
    resolved_actor_role = actor_role
 
    if actor is not None:
        resolved_actor_user_id = getattr(actor, "user_id", actor_user_id)
        resolved_actor_role = getattr(actor, "role", actor_role)
 
    log = AuditLog(
        actor_user_id=resolved_actor_user_id,
        actor_role=str(resolved_actor_role or "SYSTEM").upper(),
        action=action,
        module=module,
        record_type=record_type,
        record_id=record_id,
        description=description,
        previous_data=to_json_text(previous_data),
        new_data=to_json_text(new_data),
        reason=reason,
    )
 
    db.add(log)
    db.flush()
    return log
