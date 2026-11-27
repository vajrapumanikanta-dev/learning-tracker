from collections import defaultdict
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import StudySession, Subject, Topic
from app.schemas.analytics import (
    ActivityAnalytics,
    AnalyticsSummary,
    DailyStudyPoint,
    LearningAnalytics,
    StudyPeriodPoint,
    SubjectAnalytics,
)
from app.schemas.study_sessions import ActivityType

ACTIVITY_TYPES: tuple[ActivityType, ...] = (
    "theory",
    "practical_coding",
    "exercises",
    "projects",
    "revision",
    "interview_preparation",
    "research",
    "other",
)


def _validate_range(start_date: date, end_date: date) -> int:
    if start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )
    day_count = (end_date - start_date).days + 1
    if day_count > 366:
        raise HTTPException(
            status_code=422,
            detail="Analytics date ranges must not exceed 366 days.",
        )
    return day_count


def _streak_lengths(active_dates: list[date]) -> tuple[int, int]:
    if not active_dates:
        return 0, 0
    longest = 1
    run = 1
    for previous, current in zip(active_dates, active_dates[1:]):
        if previous - current == timedelta(days=1):
            run += 1
            longest = max(longest, run)
        else:
            run = 1
    current_streak = 0
    if active_dates[0] == date.today():
        current_streak = 1
        for previous, current in zip(active_dates, active_dates[1:]):
            if previous - current != timedelta(days=1):
                break
            current_streak += 1
    return current_streak, longest


def _period_points(
    daily: list[DailyStudyPoint],
    start_date: date,
    end_date: date,
    monthly: bool,
) -> list[StudyPeriodPoint]:
    buckets: dict[date, list[DailyStudyPoint]] = defaultdict(list)
    for point in daily:
        if monthly:
            bucket_start = point.study_date.replace(day=1)
        else:
            bucket_start = point.study_date - timedelta(
                days=point.study_date.weekday()
            )
        buckets[bucket_start].append(point)

    periods: list[StudyPeriodPoint] = []
    for bucket_start, points in sorted(buckets.items()):
        if monthly:
            if bucket_start.month == 12:
                next_start = date(bucket_start.year + 1, 1, 1)
            else:
                next_start = date(bucket_start.year, bucket_start.month + 1, 1)
            bucket_end = next_start - timedelta(days=1)
        else:
            bucket_end = bucket_start + timedelta(days=6)
        visible_start = max(start_date, bucket_start)
        visible_end = min(end_date, bucket_end)
        actual = sum(point.actual_minutes for point in points)
        active_days = sum(point.actual_minutes > 0 for point in points)
        visible_day_count = (visible_end - visible_start).days + 1
        periods.append(
            StudyPeriodPoint(
                period=bucket_start.isoformat(),
                start_date=visible_start,
                end_date=visible_end,
                planned_minutes=sum(point.planned_minutes for point in points),
                actual_minutes=actual,
                session_count=sum(point.session_count for point in points),
                active_days=active_days,
                consistency_percent=round(active_days / visible_day_count * 100, 2),
            )
        )
    return periods


def get_learning_analytics(
    session: Session,
    start_date: date,
    end_date: date,
) -> LearningAnalytics:
    day_count = _validate_range(start_date, end_date)
    study_rows = session.execute(
        select(
            StudySession.study_date,
            func.coalesce(func.sum(StudySession.planned_minutes), 0),
            func.coalesce(func.sum(StudySession.actual_minutes), 0),
            func.count(StudySession.id),
        )
        .where(StudySession.study_date.between(start_date, end_date))
        .group_by(StudySession.study_date)
        .order_by(StudySession.study_date)
    ).all()
    totals_by_date = {
        row[0]: (int(row[1]), int(row[2]), int(row[3])) for row in study_rows
    }

    daily: list[DailyStudyPoint] = []
    current = start_date
    while current <= end_date:
        planned, actual, count = totals_by_date.get(current, (0, 0, 0))
        daily.append(
            DailyStudyPoint(
                study_date=current,
                planned_minutes=planned,
                actual_minutes=actual,
                session_count=count,
            )
        )
        current += timedelta(days=1)

    total_planned = sum(point.planned_minutes for point in daily)
    total_actual = sum(point.actual_minutes for point in daily)
    session_count = sum(point.session_count for point in daily)
    active_dates = [
        point.study_date for point in daily if point.actual_minutes > 0
    ]
    _, longest_streak = _streak_lengths(list(reversed(active_dates)))
    current_date = date.today()
    history_dates = session.scalars(
        select(StudySession.study_date)
        .where(
            StudySession.study_date <= current_date,
            StudySession.actual_minutes > 0,
        )
        .distinct()
        .order_by(StudySession.study_date.desc())
    ).all()
    current_streak, _ = _streak_lengths(history_dates)

    activity_rows = session.execute(
        select(
            StudySession.activity_type,
            func.coalesce(func.sum(StudySession.actual_minutes), 0),
            func.coalesce(func.sum(StudySession.planned_minutes), 0),
            func.count(StudySession.id),
        )
        .where(StudySession.study_date.between(start_date, end_date))
        .group_by(StudySession.activity_type)
    ).all()
    activity_totals = {
        row[0]: (int(row[1]), int(row[2]), int(row[3])) for row in activity_rows
    }

    subject_study_rows = session.execute(
        select(
            StudySession.subject_id,
            func.coalesce(func.sum(StudySession.actual_minutes), 0),
            func.count(StudySession.id),
        )
        .where(StudySession.study_date.between(start_date, end_date))
        .group_by(StudySession.subject_id)
    ).all()
    subject_study = {
        row[0]: (int(row[1]), int(row[2])) for row in subject_study_rows
    }
    topic_rows = session.execute(
        select(
            Subject.id,
            Subject.name,
            func.count(Topic.id),
            func.coalesce(
                func.sum(case((Topic.status == "completed", 1), else_=0)),
                0,
            ),
        )
        .select_from(Subject)
        .outerjoin(Topic, Topic.subject_id == Subject.id)
        .group_by(Subject.id, Subject.name)
        .order_by(Subject.name)
    ).all()
    subjects = []
    for row in topic_rows:
        total_topics = int(row[2])
        completed_topics = int(row[3])
        actual_minutes, subject_sessions = subject_study.get(row[0], (0, 0))
        subjects.append(
            SubjectAnalytics(
                subject_id=row[0],
                subject_name=row[1],
                actual_minutes=actual_minutes,
                session_count=subject_sessions,
                total_topics=total_topics,
                completed_topics=completed_topics,
                completion_percent=(
                    round(completed_topics / total_topics * 100, 2)
                    if total_topics
                    else 0.0
                ),
            )
        )

    active_study_days = len(active_dates)
    return LearningAnalytics(
        summary=AnalyticsSummary(
            start_date=start_date,
            end_date=end_date,
            total_actual_minutes=total_actual,
            total_planned_minutes=total_planned,
            difference_minutes=total_actual - total_planned,
            session_count=session_count,
            average_daily_study_minutes=round(total_actual / day_count, 2),
            active_study_days=active_study_days,
            current_streak_days=current_streak,
            longest_streak_days=longest_streak,
            weekly_consistency_percent=round(
                active_study_days / day_count * 100, 2
            ),
        ),
        daily=daily,
        weekly=_period_points(daily, start_date, end_date, monthly=False),
        monthly=_period_points(daily, start_date, end_date, monthly=True),
        subjects=subjects,
        activities=[
            ActivityAnalytics(
                activity_type=activity,
                actual_minutes=activity_totals.get(activity, (0, 0, 0))[0],
                planned_minutes=activity_totals.get(activity, (0, 0, 0))[1],
                session_count=activity_totals.get(activity, (0, 0, 0))[2],
            )
            for activity in ACTIVITY_TYPES
        ],
    )
