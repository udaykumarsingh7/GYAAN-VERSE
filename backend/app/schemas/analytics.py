from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LogStudySessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: str = Field(default="general", min_length=1, max_length=50)
    duration_minutes: int = Field(..., ge=1, le=720)
    document_id: Optional[str] = None
