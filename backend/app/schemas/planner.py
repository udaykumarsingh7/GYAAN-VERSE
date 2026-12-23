from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

TaskPriority = Literal["high", "medium", "low"]
TaskType = Literal["read", "summary", "flashcards", "quiz", "revision"]
TaskStatus = Literal["pending", "completed"]


class CreateTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=160)
    task_date: date
    start_time: Optional[str] = Field(default=None, max_length=8)
    duration_minutes: int = Field(default=30, ge=5, le=480)
    topic: str = Field(default="", max_length=100)
    document_id: Optional[str] = None
    priority: TaskPriority = "medium"
    task_type: TaskType = "revision"

    @field_validator("title", "topic")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class UpdateTaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    task_date: Optional[date] = None
    start_time: Optional[str] = Field(default=None, max_length=8)
    duration_minutes: Optional[int] = Field(default=None, ge=5, le=480)
    topic: Optional[str] = Field(default=None, max_length=100)
    priority: Optional[TaskPriority] = None
    task_type: Optional[TaskType] = None
    status: Optional[TaskStatus] = None


class GenerateScheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: int = Field(default=7, ge=1, le=14)
    daily_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    start_date: Optional[date] = None
