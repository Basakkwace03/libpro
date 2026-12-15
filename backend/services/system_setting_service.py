from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models.system_setting import SystemSetting


# ==========================================================
# DEFAULT SYSTEM SETTINGS
# ==========================================================

DEFAULT_SETTINGS = {
    "daily_overdue_fine_rate": {
        "setting_value": "100.00",
        "value_type": "decimal",
        "description": (
            "Amount charged for every day that a borrowed "
            "book remains overdue."
        )
    },

    "loan_duration_days": {
        "setting_value": "14",
        "value_type": "integer",
        "description": (
            "Standard number of days allowed for borrowing "
            "a book."
        )
    },

    "maximum_books_per_member": {
        "setting_value": "3",
        "value_type": "integer",
        "description": (
            "Maximum number of books a member may borrow "
            "at the same time."
        )
    },

    "maximum_outstanding_fine": {
        "setting_value": "1000.00",
        "value_type": "decimal",
        "description": (
            "Maximum unpaid fine a member may have before "
            "borrowing is restricted."
        )
    },

    "reservation_collection_days": {
        "setting_value": "3",
        "value_type": "integer",
        "description": (
            "Number of days given to a member to collect "
            "a reserved book."
        )
    }
}


# ==========================================================
# CREATE DEFAULT SETTINGS
# ==========================================================

def create_default_settings(
    db: Session
) -> None:
    """
    Creates the default system settings when they do not
    already exist.

    Existing administrator changes are not overwritten.
    """

    for setting_key, setting_data in DEFAULT_SETTINGS.items():

        existing_setting = (
            db.query(SystemSetting)
            .filter(
                SystemSetting.setting_key == setting_key
            )
            .first()
        )

        if existing_setting:
            continue

        new_setting = SystemSetting(
            setting_key=setting_key,
            setting_value=setting_data["setting_value"],
            value_type=setting_data["value_type"],
            description=setting_data["description"]
        )

        db.add(new_setting)

    db.flush()


# ==========================================================
# GET ONE SETTING RECORD
# ==========================================================

def get_setting(
    db: Session,
    setting_key: str
) -> SystemSetting:
    """
    Returns one system-setting database record.
    """

    setting = (
        db.query(SystemSetting)
        .filter(
            SystemSetting.setting_key == setting_key
        )
        .first()
    )

    if not setting:

        raise HTTPException(
            status_code=404,
            detail=(
                f"System setting '{setting_key}' "
                "was not found."
            )
        )

    return setting


# ==========================================================
# VALIDATE SETTING VALUE
# ==========================================================

def validate_setting_value(
    setting_key: str,
    setting_value: str
) -> str:
    """
    Validates a setting according to its configured type.

    The returned value remains a string because the database
    stores all setting values in the setting_value column.
    """

    if setting_key not in DEFAULT_SETTINGS:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported system setting: "
                f"{setting_key}."
            )
        )

    cleaned_value = setting_value.strip()

    if not cleaned_value:

        raise HTTPException(
            status_code=422,
            detail="Setting value cannot be empty."
        )

    value_type = (
        DEFAULT_SETTINGS[setting_key]["value_type"]
    )

    if value_type == "integer":

        try:

            integer_value = int(cleaned_value)

        except ValueError as error:

            raise HTTPException(
                status_code=422,
                detail=(
                    f"'{setting_key}' must contain "
                    "a whole number."
                )
            ) from error

        if integer_value <= 0:

            raise HTTPException(
                status_code=422,
                detail=(
                    f"'{setting_key}' must be greater "
                    "than zero."
                )
            )

        return str(integer_value)

    if value_type == "decimal":

        try:

            decimal_value = Decimal(cleaned_value)

        except InvalidOperation as error:

            raise HTTPException(
                status_code=422,
                detail=(
                    f"'{setting_key}' must contain "
                    "a valid amount."
                )
            ) from error

        if decimal_value < Decimal("0"):

            raise HTTPException(
                status_code=422,
                detail=(
                    f"'{setting_key}' cannot be negative."
                )
            )

        return str(
            decimal_value.quantize(
                Decimal("0.01")
            )
        )

    return cleaned_value


# ==========================================================
# UPDATE A SETTING
# ==========================================================

def update_setting(
    db: Session,
    setting_key: str,
    setting_value: str,
    updated_by: int
) -> SystemSetting:
    """
    Updates an existing setting after validating its value.
    """

    setting = get_setting(
        db=db,
        setting_key=setting_key
    )

    validated_value = validate_setting_value(
        setting_key=setting_key,
        setting_value=setting_value
    )

    setting.setting_value = validated_value
    setting.updated_by = updated_by

    db.flush()
    db.refresh(setting)

    return setting


# ==========================================================
# GET INTEGER SETTING VALUE
# ==========================================================

def get_integer_setting(
    db: Session,
    setting_key: str
) -> int:
    """
    Returns a system setting as an integer.

    Example:
        loan_duration_days
    """

    setting = get_setting(
        db=db,
        setting_key=setting_key
    )

    try:

        return int(setting.setting_value)

    except ValueError as error:

        raise RuntimeError(
            f"System setting '{setting_key}' does not "
            "contain a valid integer."
        ) from error


# ==========================================================
# GET DECIMAL SETTING VALUE
# ==========================================================

def get_decimal_setting(
    db: Session,
    setting_key: str
) -> Decimal:
    """
    Returns a system setting as a Decimal value.

    Example:
        daily_overdue_fine_rate
    """

    setting = get_setting(
        db=db,
        setting_key=setting_key
    )

    try:

        return Decimal(setting.setting_value)

    except InvalidOperation as error:

        raise RuntimeError(
            f"System setting '{setting_key}' does not "
            "contain a valid decimal amount."
        ) from error
