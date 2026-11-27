from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.roadmap import PaginatedResult, UpdatePayload

ActivityType = Literal[
    "theory",
    "practical_coding",
    "exercises",
    "projects",
    "revision",
    "interview_preparation",
    "research",
    "other",
]
StudyDifficulty = Literal["easy", "medium", "hard"]
StudySort = Literal["recent", "oldest", "longest", "shortest"]


class StudySessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: UUID
    topic_id: UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    activity_type: ActivityType
    study_date: date
    start_time: time | None = None
    end_time: time | None = None
    planned_minutes: int = Field(default=0, ge=0, le=1440)
    actual_minutes: int = Field(default=0, ge=0, le=1440)
    notes: str | None = None
    difficulty: StudyDifficulty | None = None
    productivity: int | None = Field(default=None, ge=1, le=5)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Session title must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("End time must be later than start time.")
        return self


class StudySessionUpdate(UpdatePayload):
    nullable_fields = frozenset(
        {"topic_id", "start_time", "end_time", "notes", "difficulty", "productivity"}
    )

    subject_id: UUID | None = None
    topic_id: UUID | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    activity_type: ActivityType | None = None
    study_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    planned_minutes: int | None = Field(default=None, ge=0, le=1440)
    actual_minutes: int | None = Field(default=None, ge=0, le=1440)
    notes: str | None = None
    difficulty: StudyDifficulty | None = None
    productivity: int | None = Field(default=None, ge=1, le=5)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Session title must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("End time must be later than start time.")
        return self


class StudySessionRead(BaseModel):
    id: UUID
    subject_id: UUID
    subject_name: str
    topic_id: UUID | None
    topic_name: str | None
    title: str
    activity_type: ActivityType
    study_date: date
    start_time: time | None
    end_time: time | None
    planned_minutes: int
    actual_minutes: int
    notes: str | None
    difficulty: StudyDifficulty | None
    productivity: int | None
    created_at: datetime
    updated_at: datetime


class StudySubjectSummary(BaseModel):
    subject_id: UUID
    subject_name: str
    session_count: int
    planned_minutes: int
    actual_minutes: int


class StudyActivitySummary(BaseModel):
    activity_type: ActivityType
    session_count: int


class StudySessionSummary(BaseModel):
    start_date: date
    end_date: date
    session_count: int
    planned_minutes: int
    actual_minutes: int
    difference_minutes: int
    subjects_studied: list[StudySubjectSummary]
    activity_types: list[StudyActivitySummary]


StudySessionPage = PaginatedResult[StudySessionRead]
