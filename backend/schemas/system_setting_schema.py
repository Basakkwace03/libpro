from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    field_validator
)


# ==========================================================
# UPDATE A SYSTEM SETTING
# ==========================================================

class SystemSettingUpdate(BaseModel):
    """
    Data accepted when the administrator changes
    an existing system setting.
    """

    setting_value: str

    @field_validator("setting_value")
    @classmethod
    def validate_setting_value(
        cls,
        value: str
    ) -> str:

        cleaned_value = value.strip()

        if not cleaned_value:

            raise ValueError(
                "Setting value cannot be empty."
            )

        return cleaned_value


# ==========================================================
# SYSTEM SETTING RESPONSE
# ==========================================================

class SystemSettingResponse(BaseModel):
    """
    Data returned when a system setting is viewed
    or successfully updated.
    """

    setting_id: int

    setting_key: str

    setting_value: str

    value_type: str

    description: Optional[str] = None

    updated_at: datetime

    updated_by: Optional[int] = None

    model_config = ConfigDict(
        from_attributes=True
    )
