from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.study_sessions import ActivityType


class AnalyticsSummary(BaseModel):
    start_date: date
    end_date: date
    total_actual_minutes: int
    total_planned_minutes: int
    difference_minutes: int
    session_count: int
    average_daily_study_minutes: float
    active_study_days: int
    current_streak_days: int
    longest_streak_days: int
    weekly_consistency_percent: float


class DailyStudyPoint(BaseModel):
    study_date: date
    planned_minutes: int
    actual_minutes: int
    session_count: int


class StudyPeriodPoint(BaseModel):
    period: str
    start_date: date
    end_date: date
    planned_minutes: int
    actual_minutes: int
    session_count: int
    active_days: int
    consistency_percent: float


class SubjectAnalytics(BaseModel):
    subject_id: UUID
    subject_name: str
    actual_minutes: int
    session_count: int
    total_topics: int
    completed_topics: int
    completion_percent: float


class ActivityAnalytics(BaseModel):
    activity_type: ActivityType
    actual_minutes: int
    planned_minutes: int
    session_count: int


class LearningAnalytics(BaseModel):
    summary: AnalyticsSummary
    daily: list[DailyStudyPoint]
    weekly: list[StudyPeriodPoint]
    monthly: list[StudyPeriodPoint]
    subjects: list[SubjectAnalytics]
    activities: list[ActivityAnalytics]
