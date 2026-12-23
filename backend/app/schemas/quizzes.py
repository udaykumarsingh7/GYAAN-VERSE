from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DifficultyLevel = Literal["easy", "medium", "hard"]
QuestionType = Literal["mcq", "fill_blank", "short_answer"]


class GenerateQuizRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(..., min_length=1)
    difficulty: DifficultyLevel = "medium"
    question_count: int = Field(default=10, ge=5, le=20)
    question_types: list[QuestionType] = Field(default_factory=lambda: ["mcq"], min_length=1)

    @field_validator("question_types")
    @classmethod
    def deduplicate_types(cls, values: list[QuestionType]) -> list[QuestionType]:
        seen: list[QuestionType] = []
        for item in values:
            if item not in seen:
                seen.append(item)
        return seen


class SubmitQuizAttemptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: dict[str, Any] = Field(default_factory=dict)
    duration_seconds: int = Field(default=0, ge=0, le=14400)
