from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExamDateItem(BaseModel):
    """Single subject exam entry stored inside student preferences."""

    model_config = ConfigDict(extra="forbid")

    subject: str = Field(..., min_length=1, max_length=100)
    date: date
    document_ids: list[str] = Field(default_factory=list)

    @field_validator("subject")
    @classmethod
    def strip_subject(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Subject name cannot be blank.")
        return cleaned


class ProfileUpdateRequest(BaseModel):
    """Allowed fields for PATCH /api/v1/profile.

    uid and email are intentionally excluded so clients cannot tamper with ownership.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    institution: Optional[str] = Field(default=None, max_length=150)
    semester: Optional[str] = Field(default=None, max_length=50)
    timezone: Optional[str] = Field(default=None, min_length=1, max_length=64)
    daily_study_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    exam_dates: Optional[list[ExamDateItem]] = Field(default=None, max_length=20)

    @field_validator("full_name", "institution", "semester", "timezone")
    @classmethod
    def strip_strings(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return value.strip()


class ProfileResponse(BaseModel):
    """Serialized student profile returned by the API."""

    uid: str
    email: str
    full_name: str
    institution: str = ""
    semester: str = ""
    timezone: str = "UTC"
    daily_study_minutes: int = 120
    exam_dates: list[dict] = Field(default_factory=list)
    created_at: str
    updated_at: str
