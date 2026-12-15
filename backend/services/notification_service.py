from collections.abc import Iterable

from sqlalchemy.orm import Session

from core.constants import NotificationType
from models.notification import Notification
from models.user import User


def create_internal_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = NotificationType.GENERAL,
) -> Notification:
    """Create an in-application notification without committing."""
    notification = Notification(
        user_id=user_id,
        title=title.strip(),
        message=message.strip(),
        notification_type=notification_type,
        is_read=False,
        is_deleted_by_user=False,
    )
    db.add(notification)
    db.flush()
    return notification


def create_role_notifications(
    db: Session,
    roles: Iterable[str],
    title: str,
    message: str,
    notification_type: str = NotificationType.GENERAL,
    exclude_user_ids: Iterable[int] = (),
) -> list[Notification]:
    normalized_roles = {str(role).upper() for role in roles}
    excluded = {int(user_id) for user_id in exclude_user_ids}

    users = (
        db.query(User)
        .filter(
            User.is_active.is_(True),
            User.role.in_(normalized_roles),
        )
        .all()
    )

    notifications = []
    for user in users:
        if user.user_id in excluded:
            continue
        notifications.append(
            create_internal_notification(
                db=db,
                user_id=user.user_id,
                title=title,
                message=message,
                notification_type=notification_type,
            )
        )
    return notifications


def create_librarian_notifications(
    db: Session,
    title: str,
    message: str,
    notification_type: str,
) -> list[Notification]:
    return create_role_notifications(
        db=db,
        roles=("LIBRARIAN",),
        title=title,
        message=message,
        notification_type=notification_type,
    )

