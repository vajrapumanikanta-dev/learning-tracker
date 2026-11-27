from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel


class DashboardOverview(BaseModel):
    overall_progress_percent: float
    total_subjects: int
    completed_subjects: int
    total_topics: int
    completed_topics: int
    total_study_hours: float


class PhaseProgress(BaseModel):
    phase_id: UUID
    name: str
    display_order: int
    status: str
    total_subjects: int
    total_topics: int
    completed_topics: int
    progress_percent: float


class SubjectProgress(BaseModel):
    subject_id: UUID
    name: str
    phase_id: UUID
    phase_name: str
    display_order: int
    total_topics: int
    completed_topics: int
    progress_percent: float
    is_completed: bool


class StudyDayStats(BaseModel):
    study_date: date
    planned_minutes: int
    actual_minutes: int
    session_count: int


class StudyPeriodStats(BaseModel):
    start_date: date
    end_date: date
    planned_minutes: int
    actual_minutes: int
    session_count: int
    days: list[StudyDayStats]


class TodayStudyStats(BaseModel):
    study_date: date
    planned_minutes: int
    actual_minutes: int
    session_count: int


class RecentActivity(BaseModel):
    id: UUID
    event_type: str
    summary: str
    occurred_at: datetime
    entity_type: str


class UpcomingTask(BaseModel):
    id: UUID
    task_type: str
    title: str
    due_date: date
    subject_name: str
    topic_name: str | None = None
    status: str | None = None
    priority: str | None = None


class DashboardSummary(BaseModel):
    overview: DashboardOverview
    current_phase: PhaseProgress | None
    today: TodayStudyStats
    weekly: StudyPeriodStats
    monthly: StudyPeriodStats
    phases: list[PhaseProgress]
    subjects: list[SubjectProgress]
    recent_activities: list[RecentActivity]
    upcoming_tasks: list[UpcomingTask]
