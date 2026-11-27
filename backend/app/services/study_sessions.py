from datetime import date, datetime, timezone
from math import ceil
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ResourceConflict
from app.models import ActivityLog, StudySession, Subject, Topic
from app.repositories.learning import commit_changes, delete, get_page
from app.schemas.roadmap import PaginatedResult
from app.schemas.study_sessions import (
    StudySessionCreate,
    StudySessionRead,
    StudySessionSummary,
    StudySessionUpdate,
    StudySort,
    StudySubjectSummary,
    StudyActivitySummary,
)


def _require(session: Session, model, resource_id: UUID, name: str):
    resource = session.get(model, resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail=f"{name} not found.")
    return resource


def _validate_relationship(
    session: Session,
    subject_id: UUID,
    topic_id: UUID | None,
) -> tuple[Subject, Topic | None]:
    subject = _require(session, Subject, subject_id, "Subject")
    topic = _require(session, Topic, topic_id, "Topic") if topic_id else None
    if topic is not None and topic.subject_id != subject.id:
        raise HTTPException(
            status_code=422,
            detail="The selected topic does not belong to the selected subject.",
        )
    return subject, topic


def _read(record: StudySession) -> StudySessionRead:
    return StudySessionRead(
        id=record.id,
        subject_id=record.subject_id,
        subject_name=record.subject.name,
        topic_id=record.topic_id,
        topic_name=record.topic.name if record.topic else None,
        title=record.title,
        activity_type=record.activity_type,
        study_date=record.study_date,
        start_time=record.start_time,
        end_time=record.end_time,
        planned_minutes=record.planned_minutes,
        actual_minutes=record.actual_minutes,
        notes=record.notes,
        difficulty=record.difficulty,
        productivity=record.productivity,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _log_event(
    event_type: str,
    summary: str,
    record: StudySession,
) -> ActivityLog:
    return ActivityLog(
        event_type=event_type,
        summary=summary,
        occurred_at=datetime.now(timezone.utc),
        entity_type="study_session",
        entity_id=record.id,
        details={
            "subject_id": str(record.subject_id),
            "topic_id": str(record.topic_id) if record.topic_id else None,
            "study_date": record.study_date.isoformat(),
            "actual_minutes": record.actual_minutes,
        },
    )


def _page_result(items, total: int, page: int, page_size: int):
    return PaginatedResult(
        items=[_read(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )


def list_study_sessions(
    session: Session,
    page: int = 1,
    page_size: int = 20,
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    activity_type: str | None = None,
    difficulty: str | None = None,
    search: str | None = None,
    sort: StudySort = "recent",
) -> PaginatedResult[StudySessionRead]:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )
    statement = select(StudySession).options(
        joinedload(StudySession.subject),
        joinedload(StudySession.topic),
    )
    if date_from is not None:
        statement = statement.where(StudySession.study_date >= date_from)
    if date_to is not None:
        statement = statement.where(StudySession.study_date <= date_to)
    if subject_id is not None:
        statement = statement.where(StudySession.subject_id == subject_id)
    if topic_id is not None:
        statement = statement.where(StudySession.topic_id == topic_id)
    if activity_type is not None:
        statement = statement.where(StudySession.activity_type == activity_type)
    if difficulty is not None:
        statement = statement.where(StudySession.difficulty == difficulty)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(StudySession.title.ilike(pattern), StudySession.notes.ilike(pattern))
        )
    if sort == "oldest":
        statement = statement.order_by(
            StudySession.study_date, StudySession.created_at, StudySession.id
        )
    elif sort == "longest":
        statement = statement.order_by(
            StudySession.actual_minutes.desc(),
            StudySession.study_date.desc(),
            StudySession.id,
        )
    elif sort == "shortest":
        statement = statement.order_by(
            StudySession.actual_minutes,
            StudySession.study_date.desc(),
            StudySession.id,
        )
    else:
        statement = statement.order_by(
            StudySession.study_date.desc(),
            StudySession.created_at.desc(),
            StudySession.id,
        )
    items, total = get_page(session, statement, page, page_size)
    return _page_result(items, total, page, page_size)


def get_today_study_sessions(
    session: Session,
    today: date | None = None,
) -> list[StudySessionRead]:
    study_date = today or date.today()
    records = session.scalars(
        select(StudySession)
        .options(joinedload(StudySession.subject), joinedload(StudySession.topic))
        .where(StudySession.study_date == study_date)
        .order_by(StudySession.created_at.desc(), StudySession.id)
    ).all()
    return [_read(record) for record in records]


def get_study_session_summary(
    session: Session,
    start_date: date,
    end_date: date,
) -> StudySessionSummary:
    if start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )

    date_filter = StudySession.study_date.between(start_date, end_date)
    totals = session.execute(
        select(
            func.count(StudySession.id),
            func.coalesce(func.sum(StudySession.planned_minutes), 0),
            func.coalesce(func.sum(StudySession.actual_minutes), 0),
        ).where(date_filter)
    ).one()
    subject_rows = session.execute(
        select(
            Subject.id,
            Subject.name,
            func.count(StudySession.id),
            func.coalesce(func.sum(StudySession.planned_minutes), 0),
            func.coalesce(func.sum(StudySession.actual_minutes), 0),
        )
        .join(StudySession, StudySession.subject_id == Subject.id)
        .where(date_filter)
        .group_by(Subject.id, Subject.name)
        .order_by(Subject.name)
    ).all()
    activity_rows = session.execute(
        select(StudySession.activity_type, func.count(StudySession.id))
        .where(date_filter)
        .group_by(StudySession.activity_type)
        .order_by(StudySession.activity_type)
    ).all()
    planned_minutes = int(totals[1] or 0)
    actual_minutes = int(totals[2] or 0)
    return StudySessionSummary(
        start_date=start_date,
        end_date=end_date,
        session_count=int(totals[0]),
        planned_minutes=planned_minutes,
        actual_minutes=actual_minutes,
        difference_minutes=actual_minutes - planned_minutes,
        subjects_studied=[
            StudySubjectSummary(
                subject_id=row[0],
                subject_name=row[1],
                session_count=int(row[2]),
                planned_minutes=int(row[3]),
                actual_minutes=int(row[4]),
            )
            for row in subject_rows
        ],
        activity_types=[
            StudyActivitySummary(
                activity_type=row[0],
                session_count=int(row[1]),
            )
            for row in activity_rows
        ],
    )


def get_study_session(session: Session, session_id: UUID) -> StudySessionRead:
    record = session.scalar(
        select(StudySession)
        .options(joinedload(StudySession.subject), joinedload(StudySession.topic))
        .where(StudySession.id == session_id)
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Study session not found.")
    return _read(record)


def create_study_session(
    session: Session,
    payload: StudySessionCreate,
    idempotency_key: UUID | None = None,
) -> StudySessionRead:
    if idempotency_key is not None:
        existing = session.scalar(
            select(StudySession).where(
                StudySession.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            values = payload.model_dump()
            if any(getattr(existing, field) != value for field, value in values.items()):
                raise ResourceConflict(
                    "This timer save key was already used for a different session."
                )
            return get_study_session(session, existing.id)

    subject, topic = _validate_relationship(
        session, payload.subject_id, payload.topic_id
    )
    record = StudySession(
        **payload.model_dump(exclude={"subject_id", "topic_id"}),
        subject=subject,
        topic=topic,
        status="completed",
        idempotency_key=idempotency_key,
    )
    session.add(record)
    session.flush()
    session.add(_log_event("study_session.created", record.title, record))
    commit_changes(session)
    session.refresh(record)
    return _read(record)


def update_study_session(
    session: Session,
    session_id: UUID,
    payload: StudySessionUpdate,
) -> StudySessionRead:
    record = _require(session, StudySession, session_id, "Study session")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    subject_id = changes.pop("subject_id", record.subject_id)
    topic_id = changes.pop("topic_id", record.topic_id)
    subject, topic = _validate_relationship(session, subject_id, topic_id)
    start_time = changes.get("start_time", record.start_time)
    end_time = changes.get("end_time", record.end_time)
    if start_time is not None and end_time is not None and end_time <= start_time:
        raise HTTPException(
            status_code=422,
            detail="End time must be later than start time.",
        )
    record.subject = subject
    record.topic = topic
    for field, value in changes.items():
        setattr(record, field, value)
    session.add(_log_event("study_session.updated", record.title, record))
    commit_changes(session)
    session.refresh(record)
    return _read(record)


def delete_study_session(session: Session, session_id: UUID) -> None:
    record = _require(session, StudySession, session_id, "Study session")
    session.add(_log_event("study_session.deleted", record.title, record))
    delete(session, record)
