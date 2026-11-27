from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: Literal["assignment_due", "revision_due"]
    title: str
    message: str
    source_type: Literal["assignment", "revision"]
    source_id: UUID
    due_date: date
    read_at: datetime | None
    dismissed_at: datetime | None
    created_at: datetime


class NotificationCollection(BaseModel):
    unread_count: int
    items: list[NotificationRead]
