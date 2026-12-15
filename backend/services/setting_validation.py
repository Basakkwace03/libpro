from decimal import Decimal, InvalidOperation
 
 
DEFAULT_SETTING_DEFINITIONS = {
    "daily_overdue_fine_rate": "decimal",
    "loan_duration_days": "integer",
    "maximum_books_per_member": "integer",
    "maximum_outstanding_fine": "decimal",
    "reservation_collection_days": "integer",
    "account_inactivity_days": "integer",
}
 
 
class SettingValueError(ValueError):
    pass
 
 
def normalise_setting_value(setting_key: str, raw_value: str) -> str:
    value_type = DEFAULT_SETTING_DEFINITIONS.get(setting_key)
 
    if not value_type:
        raise SettingValueError(
            f"Unsupported system setting: {setting_key}."
        )
 
    value = str(raw_value).strip()
 
    if value == "":
        raise SettingValueError("Setting value cannot be empty.")
 
    if value_type == "integer":
        try:
            parsed_value = int(value)
        except ValueError as error:
            raise SettingValueError(
                f"'{setting_key}' must be a whole number."
            ) from error
 
        if parsed_value <= 0:
            raise SettingValueError(
                f"'{setting_key}' must be greater than zero."
            )
 
        return str(parsed_value)
 
    try:
        parsed_value = Decimal(value)
    except InvalidOperation as error:
        raise SettingValueError(
            f"'{setting_key}' must be a valid amount."
        ) from error
 
    if parsed_value < Decimal("0"):
        raise SettingValueError(
            f"'{setting_key}' cannot be negative."
        )
 
    return str(parsed_value.quantize(Decimal("0.01")))
