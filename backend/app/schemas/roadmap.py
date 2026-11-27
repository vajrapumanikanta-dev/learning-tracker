from datetime import date, datetime
from typing import ClassVar, Generic, Literal, TypeVar
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

LearningStatus = Literal["not_started", "in_progress", "completed"]
PhaseStatus = LearningStatus
TopicDifficulty = Literal["beginner", "intermediate", "advanced"]
LearningPriority = Literal["low", "medium", "high"]
LearningResourceType = Literal[
    "article",
    "video",
    "course",
    "documentation",
    "book",
    "repository",
    "other",
]


class UpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self):
        invalid_fields = [
            field
            for field in self.model_fields_set
            if getattr(self, field) is None and field not in self.nullable_fields
        ]
        if invalid_fields:
            raise ValueError(
                f"These fields cannot be null: {', '.join(sorted(invalid_fields))}."
            )
        return self


class PhaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    display_order: int = Field(ge=1)
    duration_weeks: int = Field(gt=0)
    start_date: date | None = None
    target_end_date: date | None = None
    status: PhaseStatus = "not_started"

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_date_order(self):
        if (
            self.start_date is not None
            and self.target_end_date is not None
            and self.target_end_date < self.start_date
        ):
            raise ValueError("Target end date must not precede the start date.")
        return self


class PhaseUpdate(UpdatePayload):
    nullable_fields = frozenset({"description", "start_date", "target_end_date"})

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    display_order: int | None = Field(default=None, ge=1)
    duration_weeks: int | None = Field(default=None, gt=0)
    start_date: date | None = None
    target_end_date: date | None = None
    status: PhaseStatus | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value


class PhaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    display_order: int
    duration_weeks: int
    start_date: date | None
    target_end_date: date | None
    status: str
    created_at: datetime
    updated_at: datetime


class WeekCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase_id: UUID
    week_number: int = Field(ge=1, le=36)
    title: str = Field(min_length=1, max_length=160)
    goal: str | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title must not be blank.")
        return value


class WeekUpdate(UpdatePayload):
    nullable_fields = frozenset({"goal"})

    phase_id: UUID | None = None
    week_number: int | None = Field(default=None, ge=1, le=36)
    title: str | None = Field(default=None, min_length=1, max_length=160)
    goal: str | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Title must not be blank.")
        return value


class WeekRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    phase_id: UUID
    week_number: int
    title: str
    goal: str | None
    created_at: datetime
    updated_at: datetime


class SubjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase_id: UUID
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    display_order: int = Field(default=0, ge=0)
    start_date: date | None = None
    target_end_date: date | None = None
    status: LearningStatus = "not_started"
    week_ids: list[UUID] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value

    @field_validator("week_ids")
    @classmethod
    def unique_week_ids(cls, value: list[UUID]) -> list[UUID]:
        if len(value) != len(set(value)):
            raise ValueError("Week IDs must not contain duplicates.")
        return value

    @model_validator(mode="after")
    def validate_date_order(self):
        if (
            self.start_date is not None
            and self.target_end_date is not None
            and self.target_end_date < self.start_date
        ):
            raise ValueError("Target end date must not precede the start date.")
        return self


class SubjectUpdate(UpdatePayload):
    nullable_fields = frozenset({"description", "start_date", "target_end_date"})

    phase_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    display_order: int | None = Field(default=None, ge=0)
    start_date: date | None = None
    target_end_date: date | None = None
    status: LearningStatus | None = None
    week_ids: list[UUID] | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value

    @field_validator("week_ids")
    @classmethod
    def unique_week_ids(cls, value: list[UUID] | None) -> list[UUID] | None:
        if value is not None and len(value) != len(set(value)):
            raise ValueError("Week IDs must not contain duplicates.")
        return value


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    phase_id: UUID
    name: str
    description: str | None
    display_order: int
    start_date: date | None
    target_end_date: date | None
    status: str
    week_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class TopicCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: UUID
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    difficulty: TopicDifficulty | None = None
    priority: LearningPriority = "medium"
    estimated_minutes: int | None = Field(default=None, ge=0)
    status: LearningStatus = "not_started"
    started_at: date | None = None
    completed_at: date | None = None
    notes: str | None = None
    display_order: int = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_date_order(self):
        if (
            self.started_at is not None
            and self.completed_at is not None
            and self.completed_at < self.started_at
        ):
            raise ValueError("Completion date must not precede the start date.")
        return self


class TopicUpdate(UpdatePayload):
    nullable_fields = frozenset(
        {
            "description",
            "difficulty",
            "estimated_minutes",
            "started_at",
            "completed_at",
            "notes",
        }
    )

    subject_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    difficulty: TopicDifficulty | None = None
    priority: LearningPriority | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)
    status: LearningStatus | None = None
    started_at: date | None = None
    completed_at: date | None = None
    notes: str | None = None
    display_order: int | None = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value


class TopicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    subject_id: UUID
    name: str
    description: str | None
    difficulty: str | None
    priority: str
    estimated_minutes: int | None
    status: str
    started_at: date | None
    completed_at: date | None
    notes: str | None
    display_order: int
    created_at: datetime
    updated_at: datetime


class SubtopicCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic_id: UUID
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: LearningStatus = "not_started"
    display_order: int = Field(default=0, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value


class SubtopicUpdate(UpdatePayload):
    nullable_fields = frozenset({"description"})

    topic_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: LearningStatus | None = None
    display_order: int | None = Field(default=None, ge=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank.")
        return value


class SubtopicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    topic_id: UUID
    name: str
    description: str | None
    status: str
    display_order: int
    created_at: datetime
    updated_at: datetime


class LearningResourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_id: UUID | None = None
    topic_id: UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    url: str = Field(min_length=1)
    resource_type: LearningResourceType
    description: str | None = None

    @field_validator("title", "url")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This value must not be blank.")
        return value

    @field_validator("url")
    @classmethod
    def require_web_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("URL must be an absolute HTTP or HTTPS address.")
        return value

    @model_validator(mode="after")
    def validate_parent(self):
        if (self.subject_id is None) == (self.topic_id is None):
            raise ValueError("Provide exactly one subject_id or topic_id.")
        return self


class LearningResourceUpdate(UpdatePayload):
    nullable_fields = frozenset({"description", "subject_id", "topic_id"})

    subject_id: UUID | None = None
    topic_id: UUID | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    url: str | None = Field(default=None, min_length=1)
    resource_type: LearningResourceType | None = None
    description: str | None = None

    @field_validator("title", "url")
    @classmethod
    def strip_required_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("This value must not be blank.")
        return value

    @field_validator("url")
    @classmethod
    def require_web_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("URL must be an absolute HTTP or HTTPS address.")
        return value


class LearningResourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    subject_id: UUID | None
    topic_id: UUID | None
    title: str
    url: str
    resource_type: str
    description: str | None
    created_at: datetime
    updated_at: datetime


PageItem = TypeVar("PageItem")


class PaginatedResult(BaseModel, Generic[PageItem]):
    items: list[PageItem]
    total: int
    page: int
    page_size: int
    pages: int
