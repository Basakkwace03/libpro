from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from auth.dependencies import require_role
from database import get_db

from models.system_setting import SystemSetting

from schemas.system_setting_schema import (
    SystemSettingResponse,
    SystemSettingUpdate
)

from services.system_setting_service import (
    DEFAULT_SETTINGS,
    create_default_settings,
    get_setting,
    update_setting
)


router = APIRouter(
    prefix="/settings",
    tags=["System Settings"]
)


# ==========================================================
# CREATE MISSING DEFAULT SETTINGS
# ==========================================================

def ensure_default_settings(
    db: Session
) -> None:
    """
    Creates any missing default settings.

    Existing values changed by the administrator
    are not overwritten.
    """

    create_default_settings(db)

    db.commit()


# ==========================================================
# ADMIN
# VIEW ALL SYSTEM SETTINGS
# ==========================================================

@router.get(
    "/",
    response_model=list[SystemSettingResponse]
)
def view_all_settings(
    db: Session = Depends(get_db),
    current_user=Depends(
        require_role("ADMIN")
    )
):
    """
    Administrator views all configurable
    system settings.
    """

    ensure_default_settings(db)

    return (
        db.query(SystemSetting)
        .order_by(
            SystemSetting.setting_key.asc()
        )
        .all()
    )


# ==========================================================
# ADMIN
# VIEW ONE SYSTEM SETTING
# ==========================================================

@router.get(
    "/{setting_key}",
    response_model=SystemSettingResponse
)
def view_setting(
    setting_key: str,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_role("ADMIN")
    )
):
    """
    Administrator views one system setting
    using its unique key.
    """

    ensure_default_settings(db)

    return get_setting(
        db=db,
        setting_key=setting_key
    )


# ==========================================================
# ADMIN
# UPDATE ONE SYSTEM SETTING
# ==========================================================

@router.put(
    "/{setting_key}",
    response_model=SystemSettingResponse
)
def edit_setting(
    setting_key: str,
    setting_data: SystemSettingUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(
        require_role("ADMIN")
    )
):
    """
    Administrator updates an existing
    system setting.
    """

    ensure_default_settings(db)

    if setting_key not in DEFAULT_SETTINGS:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported system setting: "
                f"{setting_key}."
            )
        )

    setting = update_setting(
        db=db,
        setting_key=setting_key,
        setting_value=setting_data.setting_value,
        updated_by=current_user.user_id
    )

    db.commit()

    db.refresh(setting)

    return setting
