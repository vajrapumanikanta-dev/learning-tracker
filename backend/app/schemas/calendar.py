from datetime import date, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


CalendarEventType = Literal["study_session", "revision", "assignment"]


class CalendarEvent(BaseModel):
    id: UUID
    event_type: CalendarEventType
    title: str
    event_date: date
    start_time: time | None = None
    end_time: time | None = None
    subject_id: UUID
    subject_name: str
    topic_id: UUID | None = None
    topic_name: str | None = None
    status: str
    priority: str | None = None
    details: str | None = None


class CalendarEvents(BaseModel):
    start_date: date
    end_date: date
    events: list[CalendarEvent]
    study_session_count: int
    revision_count: int
    assignment_count: int
