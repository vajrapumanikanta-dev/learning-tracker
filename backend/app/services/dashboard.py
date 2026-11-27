from datetime import date, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import (
    ActivityLog,
    Assignment,
    Phase,
    Revision,
    StudySession,
    Subject,
    Topic,
)
from app.schemas.dashboard import (
    DashboardOverview,
    DashboardSummary,
    PhaseProgress,
    RecentActivity,
    StudyDayStats,
    StudyPeriodStats,
    SubjectProgress,
    TodayStudyStats,
    UpcomingTask,
)

RECENT_ACTIVITY_LIMIT = 8
UPCOMING_TASK_LIMIT = 10


def _progress_percent(completed: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(completed / total * 100, 2)


def _hours(minutes: int) -> float:
    return round(minutes / 60, 2)


def _month_bounds(value: date) -> tuple[date, date]:
    month_start = value.replace(day=1)
    if value.month == 12:
        next_month_start = date(value.year + 1, 1, 1)
    else:
        next_month_start = date(value.year, value.month + 1, 1)
    return month_start, next_month_start


def _study_period(
    start_date: date,
    end_date: date,
    daily_totals: dict[date, tuple[int, int, int]],
) -> StudyPeriodStats:
    days: list[StudyDayStats] = []
    current_date = start_date
    while current_date <= end_date:
        planned, actual, count = daily_totals.get(current_date, (0, 0, 0))
        days.append(
            StudyDayStats(
                study_date=current_date,
                planned_minutes=planned,
                actual_minutes=actual,
                session_count=count,
            )
        )
        current_date += timedelta(days=1)

    return StudyPeriodStats(
        start_date=start_date,
        end_date=end_date,
        planned_minutes=sum(day.planned_minutes for day in days),
        actual_minutes=sum(day.actual_minutes for day in days),
        session_count=sum(day.session_count for day in days),
        days=days,
    )


def _roadmap_progress(
    session: Session,
) -> tuple[
    list[PhaseProgress],
    list[SubjectProgress],
    PhaseProgress | None,
    int,
    int,
]:
    completed_topic_count = func.coalesce(
        func.sum(case((Topic.status == "completed", 1), else_=0)),
        0,
    ).label("completed_topics")
    roadmap_rows = session.execute(
        select(
            Phase.id.label("phase_id"),
            Phase.name.label("phase_name"),
            Phase.display_order.label("phase_order"),
            Phase.status.label("phase_status"),
            Subject.id.label("subject_id"),
            Subject.name.label("subject_name"),
            Subject.display_order.label("subject_order"),
            func.count(Topic.id).label("total_topics"),
            completed_topic_count,
        )
        .select_from(Phase)
        .outerjoin(Subject, Subject.phase_id == Phase.id)
        .outerjoin(Topic, Topic.subject_id == Subject.id)
        .group_by(
            Phase.id,
            Phase.name,
            Phase.display_order,
            Phase.status,
            Subject.id,
            Subject.name,
            Subject.display_order,
        )
        .order_by(Phase.display_order, Subject.display_order, Subject.name)
    ).all()

    phase_data: dict[UUID, dict[str, Any]] = {}
    subjects: list[SubjectProgress] = []
    total_topics = 0
    completed_topics = 0

    for row in roadmap_rows:
        phase = phase_data.setdefault(
            row.phase_id,
            {
                "name": row.phase_name,
                "display_order": row.phase_order,
                "status": row.phase_status,
                "total_subjects": 0,
                "total_topics": 0,
                "completed_topics": 0,
            },
        )
        if row.subject_id is None:
            continue

        subject_total = int(row.total_topics)
        subject_completed = int(row.completed_topics)
        subjects.append(
            SubjectProgress(
                subject_id=row.subject_id,
                name=row.subject_name,
                phase_id=row.phase_id,
                phase_name=row.phase_name,
                display_order=row.subject_order,
                total_topics=subject_total,
                completed_topics=subject_completed,
                progress_percent=_progress_percent(subject_completed, subject_total),
                is_completed=(
                    subject_total > 0 and subject_completed == subject_total
                ),
            )
        )
        phase["total_subjects"] += 1
        phase["total_topics"] += subject_total
        phase["completed_topics"] += subject_completed
        total_topics += subject_total
        completed_topics += subject_completed

    phases = [
        PhaseProgress(
            phase_id=phase_id,
            name=phase["name"],
            display_order=phase["display_order"],
            status=phase["status"],
            total_subjects=phase["total_subjects"],
            total_topics=phase["total_topics"],
            completed_topics=phase["completed_topics"],
            progress_percent=_progress_percent(
                phase["completed_topics"], phase["total_topics"]
            ),
        )
        for phase_id, phase in phase_data.items()
    ]
    current_phase = next(
        (phase for phase in phases if phase.status == "in_progress"),
        None,
    )
    if current_phase is None:
        current_phase = next(
            (
                phase
                for phase in phases
                if phase.total_topics > phase.completed_topics
            ),
            None,
        )
    if current_phase is None:
        current_phase = next(
            (phase for phase in phases if phase.status != "completed"),
            None,
        )

    return phases, subjects, current_phase, total_topics, completed_topics


def _upcoming_tasks(session: Session, today: date) -> list[UpcomingTask]:
    assignment_rows = session.execute(
        select(
            Assignment.id.label("id"),
            Assignment.title.label("title"),
            Assignment.due_date.label("due_date"),
            Assignment.status.label("status"),
            Assignment.priority.label("priority"),
            Subject.name.label("subject_name"),
            Topic.name.label("topic_name"),
        )
        .join(Subject, Assignment.subject_id == Subject.id)
        .outerjoin(Topic, Assignment.topic_id == Topic.id)
        .where(
            Assignment.due_date >= today,
            Assignment.status.in_(("not_started", "in_progress")),
        )
        .order_by(Assignment.due_date, Assignment.title)
        .limit(UPCOMING_TASK_LIMIT)
    ).all()
    revision_rows = session.execute(
        select(
            Revision.id.label("id"),
            Revision.title.label("title"),
            Revision.scheduled_for.label("due_date"),
            Topic.name.label("topic_name"),
            Subject.name.label("subject_name"),
        )
        .join(Subject, Revision.subject_id == Subject.id)
        .outerjoin(Topic, Revision.topic_id == Topic.id)
        .where(
            Revision.scheduled_for >= today,
            Revision.status == "pending",
        )
        .order_by(Revision.scheduled_for, Revision.title)
        .limit(UPCOMING_TASK_LIMIT)
    ).all()

    tasks = [
        UpcomingTask(
            id=row.id,
            task_type="assignment",
            title=row.title,
            due_date=row.due_date,
            subject_name=row.subject_name,
            topic_name=row.topic_name,
            status=row.status,
            priority=row.priority,
        )
        for row in assignment_rows
    ]
    tasks.extend(
        UpcomingTask(
            id=row.id,
            task_type="revision",
            title=(
                f"Review: {row.topic_name}"
                if row.title == "Revision" and row.topic_name
                else row.title
            ),
            due_date=row.due_date,
            subject_name=row.subject_name,
            topic_name=row.topic_name,
        )
        for row in revision_rows
    )
    return sorted(
        tasks,
        key=lambda task: (task.due_date, task.task_type, task.title),
    )[:UPCOMING_TASK_LIMIT]


def get_dashboard_summary(
    session: Session,
    today: date | None = None,
) -> DashboardSummary:
    current_date = today or date.today()
    phases, subjects, current_phase, total_topics, completed_topics = (
        _roadmap_progress(session)
    )

    actual_minutes_all_time = int(
        session.scalar(
            select(func.coalesce(func.sum(StudySession.actual_minutes), 0))
        )
        or 0
    )

    month_start, next_month_start = _month_bounds(current_date)
    week_start = current_date - timedelta(days=current_date.weekday())
    week_end = week_start + timedelta(days=6)
    query_start = min(month_start, week_start)
    query_end = max(next_month_start, week_end + timedelta(days=1))
    study_rows = session.execute(
        select(
            StudySession.study_date.label("study_date"),
            func.coalesce(func.sum(StudySession.planned_minutes), 0).label(
                "planned_minutes"
            ),
            func.coalesce(func.sum(StudySession.actual_minutes), 0).label(
                "actual_minutes"
            ),
            func.count(StudySession.id).label("session_count"),
        )
        .where(
            StudySession.study_date >= query_start,
            StudySession.study_date < query_end,
        )
        .group_by(StudySession.study_date)
        .order_by(StudySession.study_date)
    ).all()
    daily_totals = {
        row.study_date: (
            int(row.planned_minutes),
            int(row.actual_minutes),
            int(row.session_count),
        )
        for row in study_rows
    }

    today_planned, today_actual, today_count = daily_totals.get(
        current_date, (0, 0, 0)
    )
    today_stats = TodayStudyStats(
        study_date=current_date,
        planned_minutes=today_planned,
        actual_minutes=today_actual,
        session_count=today_count,
    )
    weekly_stats = _study_period(week_start, week_end, daily_totals)
    monthly_stats = _study_period(
        month_start,
        next_month_start - timedelta(days=1),
        daily_totals,
    )

    activities = session.scalars(
        select(ActivityLog)
        .order_by(ActivityLog.occurred_at.desc(), ActivityLog.id)
        .limit(RECENT_ACTIVITY_LIMIT)
    ).all()
    recent_activities = [
        RecentActivity(
            id=activity.id,
            event_type=activity.event_type,
            summary=activity.summary,
            occurred_at=activity.occurred_at,
            entity_type=activity.entity_type,
        )
        for activity in activities
    ]

    overview = DashboardOverview(
        overall_progress_percent=_progress_percent(completed_topics, total_topics),
        total_subjects=len(subjects),
        completed_subjects=sum(subject.is_completed for subject in subjects),
        total_topics=total_topics,
        completed_topics=completed_topics,
        total_study_hours=_hours(actual_minutes_all_time),
    )

    return DashboardSummary(
        overview=overview,
        current_phase=current_phase,
        today=today_stats,
        weekly=weekly_stats,
        monthly=monthly_stats,
        phases=phases,
        subjects=subjects,
        recent_activities=recent_activities,
        upcoming_tasks=_upcoming_tasks(session, current_date),
    )
