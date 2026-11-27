from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.roadmap import PaginatedResult, UpdatePayload

WorkPriority = Literal["low", "medium", "high"]
RevisionStatus = Literal["pending", "completed", "skipped"]
AssignmentStatus = Literal[
    "not_started", "in_progress", "completed", "on_hold", "submitted"
]
AssignmentManageStatus = Literal[
    "not_started", "in_progress", "completed", "on_hold"
]
RevisionBucket = Literal["all", "upcoming", "overdue", "completed", "skipped"]
AssignmentBucket = Literal["all", "upcoming", "overdue", "completed"]


class RevisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    subject_id: UUID
    topic_id: UUID | None = None
    scheduled_date: date
    scheduled_time: time | None = None
    priority: WorkPriority = "medium"
    status: RevisionStatus = "pending"
    notes: str | None = None
    understanding_level: int | None = Field(default=None, ge=1, le=5)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Revision title must not be blank.")
        return value


class RevisionUpdate(UpdatePayload):
    nullable_fields = frozenset({"topic_id", "scheduled_time", "notes", "understanding_level"})

    title: str | None = Field(default=None, min_length=1, max_length=200)
    subject_id: UUID | None = None
    topic_id: UUID | None = None
    scheduled_date: date | None = None
    scheduled_time: time | None = None
    priority: WorkPriority | None = None
    status: RevisionStatus | None = None
    notes: str | None = None
    understanding_level: int | None = Field(default=None, ge=1, le=5)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Revision title must not be blank.")
        return value


class RevisionRead(BaseModel):
    id: UUID
    title: str
    subject_id: UUID
    subject_name: str
    topic_id: UUID | None
    topic_name: str | None
    scheduled_date: date
    scheduled_time: time | None
    priority: WorkPriority
    status: RevisionStatus
    notes: str | None
    understanding_level: int | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RevisionSummary(BaseModel):
    pending_count: int
    upcoming_count: int
    overdue_count: int
    completed_count: int
    skipped_count: int


class AssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    subject_id: UUID
    topic_id: UUID | None = None
    assigned_date: date | None = None
    due_date: date | None = None
    priority: WorkPriority = "medium"
    status: AssignmentManageStatus = "not_started"
    estimated_minutes: int | None = Field(default=None, ge=0)
    actual_minutes: int | None = Field(default=None, ge=0)
    notes: str | None = None
    submission_url: str | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Assignment title must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_date_order(self):
        if (
            self.assigned_date is not None
            and self.due_date is not None
            and self.due_date < self.assigned_date
        ):
            raise ValueError("Due date must not precede the assigned date.")
        return self


class AssignmentUpdate(UpdatePayload):
    nullable_fields = frozenset(
        {
            "description",
            "topic_id",
            "assigned_date",
            "due_date",
            "estimated_minutes",
            "actual_minutes",
            "notes",
            "submission_url",
        }
    )

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    subject_id: UUID | None = None
    topic_id: UUID | None = None
    assigned_date: date | None = None
    due_date: date | None = None
    priority: WorkPriority | None = None
    status: AssignmentManageStatus | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)
    actual_minutes: int | None = Field(default=None, ge=0)
    notes: str | None = None
    submission_url: str | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Assignment title must not be blank.")
        return value


class AssignmentRead(BaseModel):
    id: UUID
    title: str
    description: str | None
    subject_id: UUID
    subject_name: str
    topic_id: UUID | None
    topic_name: str | None
    assigned_date: date | None
    due_date: date | None
    priority: WorkPriority
    status: AssignmentStatus
    estimated_minutes: int | None
    actual_minutes: int | None
    notes: str | None
    submission_url: str | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AssignmentSummary(BaseModel):
    not_started_count: int
    in_progress_count: int
    on_hold_count: int
    completed_count: int
    upcoming_count: int
    overdue_count: int


RevisionPage = PaginatedResult[RevisionRead]
AssignmentPage = PaginatedResult[AssignmentRead]
