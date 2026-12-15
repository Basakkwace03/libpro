from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from core.constants import BookCopyCondition, BookCopyStatus


class BookCopyCreate(BaseModel):
    book_id: int = Field(gt=0)
    barcode: Optional[str] = Field(default=None, min_length=3, max_length=80)
    shelf_location: Optional[str] = Field(default=None, max_length=120)
    condition: str = BookCopyCondition.GOOD
    acquisition_date: Optional[date] = None

    @field_validator("condition")
    @classmethod
    def valid_condition(cls, value: str) -> str:
        if value not in BookCopyCondition.ALL:
            raise ValueError("Invalid book-copy condition.")
        return value


class BookCopyUpdate(BaseModel):
    barcode: Optional[str] = Field(default=None, min_length=3, max_length=80)
    shelf_location: Optional[str] = Field(default=None, max_length=120)
    condition: Optional[str] = None
    status: Optional[str] = None
    acquisition_date: Optional[date] = None
    reason: Optional[str] = Field(default=None, max_length=255)

    @field_validator("condition")
    @classmethod
    def valid_condition(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in BookCopyCondition.ALL:
            raise ValueError("Invalid book-copy condition.")
        return value

    @field_validator("status")
    @classmethod
    def valid_status(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in BookCopyStatus.ALL:
            raise ValueError("Invalid book-copy status.")
        return value


class BookCopyResponse(BaseModel):
    copy_id: int
    book_id: int
    barcode: str
    copy_number: int
    shelf_location: Optional[str] = None
    condition: str
    status: str
    acquisition_date: Optional[date] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class BookCopySummaryResponse(BaseModel):
    book_id: int
    title: str
    total_copies: int
    available: int
    borrowed: int
    reserved: int
    unavailable: int

