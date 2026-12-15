from decimal import Decimal, InvalidOperation
 
from fastapi import HTTPException
from sqlalchemy.orm import Session
 
from models.system_setting import SystemSetting
from services.setting_validation import (
    SettingValueError,
    normalise_setting_value,
)
 
 
DEFAULT_SETTINGS = {
    "daily_overdue_fine_rate": {
        "value": "100.00",
        "type": "decimal",
        "description": "Fine charged for each overdue day.",
    },
    "loan_duration_days": {
        "value": "14",
        "type": "integer",
        "description": "Standard number of days allowed for a loan.",
    },
    "maximum_books_per_member": {
        "value": "3",
        "type": "integer",
        "description": "Maximum active loans allowed for one member.",
    },
    "maximum_outstanding_fine": {
        "value": "1000.00",
        "type": "decimal",
        "description": "Unpaid-fine threshold that restricts borrowing.",
    },
    "reservation_collection_days": {
        "value": "3",
        "type": "integer",
        "description": "Days allowed to collect a ready reservation.",
    },
    "account_inactivity_days": {
        "value": "90",
        "type": "integer",
        "description": (
            "Number of inactive days before a non-administrator "
            "account is automatically deactivated."
        ),
    },
}
 
 
def seed_default_settings(db: Session) -> None:
    """Insert missing settings without overwriting administrator changes."""
 
    for key, definition in DEFAULT_SETTINGS.items():
        existing = (
            db.query(SystemSetting)
            .filter(SystemSetting.setting_key == key)
            .first()
        )
 
        if existing:
            continue
 
        db.add(
            SystemSetting(
                setting_key=key,
                setting_value=definition["value"],
                value_type=definition["type"],
                description=definition["description"],
            )
        )
 
    db.flush()
 
 
def get_setting_record(db: Session, setting_key: str) -> SystemSetting:
    seed_default_settings(db)
 
    setting = (
        db.query(SystemSetting)
        .filter(SystemSetting.setting_key == setting_key)
        .first()
    )
 
    if not setting:
        raise HTTPException(
            status_code=404,
            detail=f"System setting '{setting_key}' was not found.",
        )
 
    return setting
 
 
def validate_setting_value(setting_key: str, raw_value: str) -> str:
    try:
        return normalise_setting_value(setting_key, raw_value)
    except SettingValueError as error:
        message = str(error)
        status_code = 400 if message.startswith("Unsupported") else 422
        raise HTTPException(status_code=status_code, detail=message) from error
 
 
def update_setting(
    db: Session,
    setting_key: str,
    raw_value: str,
    updated_by: int,
) -> SystemSetting:
    setting = get_setting_record(db, setting_key)
    setting.setting_value = validate_setting_value(setting_key, raw_value)
    setting.updated_by = updated_by
    db.flush()
    return setting
 
 
def get_integer_setting(db: Session, setting_key: str) -> int:
    setting = get_setting_record(db, setting_key)
 
    try:
        return int(setting.setting_value)
    except ValueError as error:
        raise RuntimeError(
            f"System setting '{setting_key}' is not a valid integer."
        ) from error
 
 
def get_decimal_setting(db: Session, setting_key: str) -> Decimal:
    setting = get_setting_record(db, setting_key)
 
    try:
        return Decimal(setting.setting_value)
    except InvalidOperation as error:
        raise RuntimeError(
            f"System setting '{setting_key}' is not a valid amount."
        ) from error
