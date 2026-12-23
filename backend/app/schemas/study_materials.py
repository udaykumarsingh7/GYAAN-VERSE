from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SummaryType = Literal[
    "overview",
    "chapter",
    "topics",
    "key_points",
    "definitions",
    "revision_notes",
]


class GenerateSummaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., min_length=1)
    summary_type: SummaryType = "overview"


class GenerateFlashcardsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., min_length=1)
    count: int = Field(default=10, ge=5, le=30)


class ToggleCardMasteryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    card_id: str = Field(..., min_length=1)
    mastered: bool
