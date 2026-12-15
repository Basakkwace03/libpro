from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
 
from auth.dependencies import require_role
from database import get_db
from models.system_setting import SystemSetting
from schemas.system_setting_schema import SystemSettingResponse, SystemSettingUpdate
from services.audit_service import create_audit_log
from services.system_settings_service import (
    get_setting_record,
    seed_default_settings,
    update_setting,
)
 
 
router = APIRouter(tags=["System Settings"])
 
 
@router.get("/", response_model=list[SystemSettingResponse])
def list_system_settings(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("ADMIN", "ADMINISTRATOR")),
):
    seed_default_settings(db)
    db.commit()
    return db.query(SystemSetting).order_by(SystemSetting.setting_key.asc()).all()
 
 
@router.get("/{setting_key}", response_model=SystemSettingResponse)
def get_system_setting(
    setting_key: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("ADMIN", "ADMINISTRATOR")),
):
    setting = get_setting_record(db, setting_key)
    db.commit()
    db.refresh(setting)
    return setting
 
 
@router.put("/{setting_key}", response_model=SystemSettingResponse)
def edit_system_setting(
    setting_key: str,
    payload: SystemSettingUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("ADMIN", "ADMINISTRATOR")),
):
    existing = get_setting_record(db, setting_key)
    previous_value = existing.setting_value
 
    setting = update_setting(
        db,
        setting_key,
        payload.setting_value,
        current_user.user_id,
    )
 
    create_audit_log(
        db,
        actor=current_user,
        action="SETTING_UPDATED",
        module="System Settings",
        record_type="SystemSetting",
        record_id=setting.setting_id,
        description=f"Updated system setting '{setting_key}'.",
        previous_data={"setting_value": previous_value},
        new_data={"setting_value": setting.setting_value},
    )
 
    db.commit()
    db.refresh(setting)
    return setting
