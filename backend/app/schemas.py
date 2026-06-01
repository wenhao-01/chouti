from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Question(BaseModel):
    id: str = Field(min_length=1)
    type: str = Field(default="single", min_length=1)
    stem: str = Field(min_length=1)
    options: list[str] = Field(default_factory=list)
    answer: str | list[str]
    enabled: bool = True
    weight: float = Field(default=1.0, ge=0)

    @field_validator("id", "type", "stem", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("options", mode="before")
    @classmethod
    def normalize_options(cls, value: list[str] | None) -> list[str]:
        if not value:
            return []
        return [str(option).strip() for option in value if str(option).strip()]


class QuestionListResponse(BaseModel):
    items: list[Question]


class ImportQuestionsRequest(BaseModel):
    questions: list[Question]
    merge: bool = True


class ThemeConfig(BaseModel):
    backgroundType: Literal["color", "gradient", "image"] = "color"
    backgroundValue: str = "#ffffff"
    logoUrl: str = ""
    logoEnabled: bool = True
    logoSize: int = 56

    @field_validator("logoSize", mode="before")
    @classmethod
    def normalize_logo_size(cls, value):
        if value is None:
            return 56
        try:
            number = int(value)
        except (TypeError, ValueError):
            return 56
        return max(24, min(140, number))


class DrawConfig(BaseModel):
    selectedQuestionIds: list[str] = Field(default_factory=list)
    optionShuffle: bool = True
    animationMode: Literal["marquee", "random", "direct", "marquee_ease", "zone_elimination", "flash_snap"] = "marquee"
    stopMode: Literal["auto", "manual"] = "auto"
    titleText: str = "知识竞赛抽题系统"
    drawButtonText: str = "开始抽题"
    gridRows: int = 4
    gridColumns: int = 6
    theme: ThemeConfig = Field(default_factory=ThemeConfig)

    @field_validator("selectedQuestionIds", mode="before")
    @classmethod
    def normalize_ids(cls, value: list[str] | None) -> list[str]:
        if not value:
            return []
        normalized = [str(item).strip() for item in value if str(item).strip()]
        return list(dict.fromkeys(normalized))

    @field_validator("titleText", "drawButtonText", mode="before")
    @classmethod
    def normalize_text(cls, value: str, info):
        default_text = "知识竞赛抽题系统" if info.field_name == "titleText" else "开始抽题"
        if not isinstance(value, str):
            return default_text
        cleaned = value.strip()
        return cleaned or default_text

    @field_validator("gridRows", "gridColumns", mode="before")
    @classmethod
    def normalize_grid_number(cls, value: int, info):
        default_value = 4 if info.field_name == "gridRows" else 6
        if value is None:
            return default_value
        try:
            number = int(value)
        except (TypeError, ValueError):
            return default_value
        return max(2, min(12, number))


class DrawState(BaseModel):
    drawnQuestionIds: list[str] = Field(default_factory=list)
    lastDrawnId: str | None = None
    finished: bool = False


class DrawNextResponse(BaseModel):
    question: Question | None
    remainingCount: int
    finished: bool


class DrawFinishRequest(BaseModel):
    questionId: str

    @field_validator("questionId", mode="before")
    @classmethod
    def normalize_question_id(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value


class DrawSnapshotResponse(BaseModel):
    config: DrawConfig
    state: DrawState
    totalCount: int
    availableCount: int


class ImportResult(BaseModel):
    inserted: int
    total: int