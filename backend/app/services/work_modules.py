from datetime import date, datetime, timezone
from math import ceil
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, delete as sql_delete, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import ActivityLog, Assignment, Notification, Revision, Subject, Topic
from app.repositories.learning import commit_changes, delete, get_page
from app.schemas.roadmap import PaginatedResult
from app.schemas.work_modules import (
    AssignmentCreate,
    AssignmentRead,
    AssignmentSummary,
    AssignmentUpdate,
    RevisionCreate,
    RevisionRead,
    RevisionSummary,
    RevisionUpdate,
)

ACTIVE_ASSIGNMENT_STATUSES = ("not_started", "in_progress", "on_hold")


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


def _activity(event_type: str, record_type: str, record_id: UUID, title: str):
    return ActivityLog(
        event_type=event_type,
        summary=title,
        occurred_at=datetime.now(timezone.utc),
        entity_type=record_type,
        entity_id=record_id,
    )


def _revision_read(record: Revision) -> RevisionRead:
    return RevisionRead(
        id=record.id,
        title=record.title,
        subject_id=record.subject_id,
        subject_name=record.subject.name,
        topic_id=record.topic_id,
        topic_name=record.topic.name if record.topic else None,
        scheduled_date=record.scheduled_for,
        scheduled_time=record.scheduled_time,
        priority=record.priority,
        status=record.status,
        notes=record.notes,
        understanding_level=record.understanding_level,
        completed_at=record.completed_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _assignment_read(record: Assignment) -> AssignmentRead:
    return AssignmentRead(
        id=record.id,
        title=record.title,
        description=record.description,
        subject_id=record.subject_id,
        subject_name=record.subject.name,
        topic_id=record.topic_id,
        topic_name=record.topic.name if record.topic else None,
        assigned_date=record.assigned_date,
        due_date=record.due_date,
        priority=record.priority,
        status=record.status,
        estimated_minutes=record.estimated_minutes,
        actual_minutes=record.actual_minutes,
        notes=record.remarks,
        submission_url=record.submission_url,
        completed_at=record.completed_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _page(items, total: int, page: int, page_size: int, read):
    return PaginatedResult(
        items=[read(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )


def list_revisions(
    session: Session,
    page: int = 1,
    page_size: int = 20,
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    priority: str | None = None,
    status: str | None = None,
    bucket: str = "all",
    search: str | None = None,
    today: date | None = None,
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )
    current_date = today or date.today()
    statement = select(Revision).options(
        joinedload(Revision.subject),
        joinedload(Revision.topic),
    )
    if date_from is not None:
        statement = statement.where(Revision.scheduled_for >= date_from)
    if date_to is not None:
        statement = statement.where(Revision.scheduled_for <= date_to)
    if subject_id is not None:
        statement = statement.where(Revision.subject_id == subject_id)
    if topic_id is not None:
        statement = statement.where(Revision.topic_id == topic_id)
    if priority is not None:
        statement = statement.where(Revision.priority == priority)
    if status is not None:
        statement = statement.where(Revision.status == status)
    if bucket == "upcoming":
        statement = statement.where(
            Revision.scheduled_for >= current_date,
            Revision.status == "pending",
        )
    elif bucket == "overdue":
        statement = statement.where(
            Revision.scheduled_for < current_date,
            Revision.status == "pending",
        )
    elif bucket == "completed":
        statement = statement.where(Revision.status == "completed")
    elif bucket == "skipped":
        statement = statement.where(Revision.status == "skipped")
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(Revision.title.ilike(pattern), Revision.notes.ilike(pattern))
        )
    statement = statement.order_by(
        Revision.scheduled_for.desc(), Revision.created_at.desc(), Revision.id
    )
    items, total = get_page(session, statement, page, page_size)
    return _page(items, total, page, page_size, _revision_read)


def get_revision(session: Session, revision_id: UUID) -> RevisionRead:
    record = session.scalar(
        select(Revision)
        .options(joinedload(Revision.subject), joinedload(Revision.topic))
        .where(Revision.id == revision_id)
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Revision not found.")
    return _revision_read(record)


def create_revision(session: Session, payload: RevisionCreate) -> RevisionRead:
    subject, topic = _validate_relationship(
        session, payload.subject_id, payload.topic_id
    )
    record = Revision(
        subject=subject,
        topic=topic,
        title=payload.title,
        scheduled_for=payload.scheduled_date,
        scheduled_time=payload.scheduled_time,
        priority=payload.priority,
        status=payload.status,
        notes=payload.notes,
        understanding_level=payload.understanding_level,
        completed_at=(
            datetime.now(timezone.utc) if payload.status == "completed" else None
        ),
    )
    session.add(record)
    session.flush()
    session.add(_activity("revision.created", "revision", record.id, record.title))
    commit_changes(session)
    session.refresh(record)
    return get_revision(session, record.id)


def update_revision(
    session: Session,
    revision_id: UUID,
    payload: RevisionUpdate,
) -> RevisionRead:
    record = _require(session, Revision, revision_id, "Revision")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    subject_id = changes.pop("subject_id", record.subject_id)
    topic_id = changes.pop("topic_id", record.topic_id)
    subject, topic = _validate_relationship(session, subject_id, topic_id)
    record.subject = subject
    record.topic = topic
    if "scheduled_date" in changes:
        record.scheduled_for = changes.pop("scheduled_date")
    if "status" in changes:
        status = changes["status"]
        record.completed_at = (
            datetime.now(timezone.utc) if status == "completed" else None
        )
    for field, value in changes.items():
        setattr(record, field, value)
    session.add(_activity("revision.updated", "revision", record.id, record.title))
    commit_changes(session)
    session.refresh(record)
    return get_revision(session, record.id)


def delete_revision(session: Session, revision_id: UUID) -> None:
    record = _require(session, Revision, revision_id, "Revision")
    session.execute(
        sql_delete(Notification)
        .where(
            Notification.source_type == "revision",
            Notification.source_id == record.id,
        )
    )
    session.add(_activity("revision.deleted", "revision", record.id, record.title))
    delete(session, record)


def get_revision_summary(session: Session, today: date | None = None) -> RevisionSummary:
    current_date = today or date.today()
    rows = session.execute(
        select(Revision.status, func.count(Revision.id)).group_by(Revision.status)
    ).all()
    counts = {status: int(count) for status, count in rows}
    pending_count = counts.get("pending", 0)
    upcoming_count = int(
        session.scalar(
            select(func.count(Revision.id)).where(
                Revision.status == "pending",
                Revision.scheduled_for >= current_date,
            )
        )
        or 0
    )
    overdue_count = int(
        session.scalar(
            select(func.count(Revision.id)).where(
                Revision.status == "pending",
                Revision.scheduled_for < current_date,
            )
        )
        or 0
    )
    return RevisionSummary(
        pending_count=pending_count,
        upcoming_count=upcoming_count,
        overdue_count=overdue_count,
        completed_count=counts.get("completed", 0),
        skipped_count=counts.get("skipped", 0),
    )


def list_assignments(
    session: Session,
    page: int = 1,
    page_size: int = 20,
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    priority: str | None = None,
    status: str | None = None,
    bucket: str = "all",
    search: str | None = None,
    sort: str = "due_date",
    today: date | None = None,
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )
    current_date = today or date.today()
    statement = select(Assignment).options(
        joinedload(Assignment.subject),
        joinedload(Assignment.topic),
    )
    if date_from is not None:
        statement = statement.where(Assignment.due_date >= date_from)
    if date_to is not None:
        statement = statement.where(Assignment.due_date <= date_to)
    if subject_id is not None:
        statement = statement.where(Assignment.subject_id == subject_id)
    if topic_id is not None:
        statement = statement.where(Assignment.topic_id == topic_id)
    if priority is not None:
        statement = statement.where(Assignment.priority == priority)
    if status is not None:
        statement = statement.where(Assignment.status == status)
    if bucket == "upcoming":
        statement = statement.where(
            Assignment.due_date >= current_date,
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        )
    elif bucket == "overdue":
        statement = statement.where(
            Assignment.due_date < current_date,
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        )
    elif bucket == "completed":
        statement = statement.where(Assignment.status.in_(("completed", "submitted")))
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Assignment.title.ilike(pattern),
                Assignment.description.ilike(pattern),
                Assignment.remarks.ilike(pattern),
            )
        )
    if sort == "created":
        statement = statement.order_by(Assignment.created_at.desc(), Assignment.id)
    elif sort == "priority":
        priority_order = case(
            (Assignment.priority == "high", 0),
            (Assignment.priority == "medium", 1),
            else_=2,
        )
        statement = statement.order_by(
            priority_order, Assignment.due_date, Assignment.title
        )
    else:
        statement = statement.order_by(
            Assignment.due_date.is_(None), Assignment.due_date, Assignment.title
        )
    items, total = get_page(session, statement, page, page_size)
    return _page(items, total, page, page_size, _assignment_read)


def get_assignment(session: Session, assignment_id: UUID) -> AssignmentRead:
    record = session.scalar(
        select(Assignment)
        .options(joinedload(Assignment.subject), joinedload(Assignment.topic))
        .where(Assignment.id == assignment_id)
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    return _assignment_read(record)


def create_assignment(session: Session, payload: AssignmentCreate) -> AssignmentRead:
    subject, topic = _validate_relationship(
        session, payload.subject_id, payload.topic_id
    )
    values = payload.model_dump(exclude={"subject_id", "topic_id", "notes"})
    record = Assignment(
        **values,
        subject=subject,
        topic=topic,
        remarks=payload.notes,
        completed_at=(
            datetime.now(timezone.utc) if payload.status == "completed" else None
        ),
    )
    session.add(record)
    session.flush()
    session.add(
        _activity("assignment.created", "assignment", record.id, record.title)
    )
    commit_changes(session)
    session.refresh(record)
    return get_assignment(session, record.id)


def update_assignment(
    session: Session,
    assignment_id: UUID,
    payload: AssignmentUpdate,
) -> AssignmentRead:
    record = _require(session, Assignment, assignment_id, "Assignment")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    subject_id = changes.pop("subject_id", record.subject_id)
    topic_id = changes.pop("topic_id", record.topic_id)
    subject, topic = _validate_relationship(session, subject_id, topic_id)
    assigned_date = changes.get("assigned_date", record.assigned_date)
    due_date = changes.get("due_date", record.due_date)
    if assigned_date is not None and due_date is not None and due_date < assigned_date:
        raise HTTPException(
            status_code=422,
            detail="Due date must not precede the assigned date.",
        )
    record.subject = subject
    record.topic = topic
    if "notes" in changes:
        record.remarks = changes.pop("notes")
    if "status" in changes:
        record.completed_at = (
            datetime.now(timezone.utc)
            if changes["status"] in ("completed", "submitted")
            else None
        )
    for field, value in changes.items():
        setattr(record, field, value)
    session.add(
        _activity("assignment.updated", "assignment", record.id, record.title)
    )
    commit_changes(session)
    session.refresh(record)
    return get_assignment(session, record.id)


def delete_assignment(session: Session, assignment_id: UUID) -> None:
    record = _require(session, Assignment, assignment_id, "Assignment")
    session.execute(
        sql_delete(Notification)
        .where(
            Notification.source_type == "assignment",
            Notification.source_id == record.id,
        )
    )
    session.add(
        _activity("assignment.deleted", "assignment", record.id, record.title)
    )
    delete(session, record)


def get_assignment_summary(
    session: Session,
    today: date | None = None,
) -> AssignmentSummary:
    current_date = today or date.today()
    rows = session.execute(
        select(Assignment.status, func.count(Assignment.id)).group_by(
            Assignment.status
        )
    ).all()
    counts = {status: int(count) for status, count in rows}
    upcoming_count = int(
        session.scalar(
            select(func.count(Assignment.id)).where(
                Assignment.due_date >= current_date,
                Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
            )
        )
        or 0
    )
    overdue_count = int(
        session.scalar(
            select(func.count(Assignment.id)).where(
                Assignment.due_date < current_date,
                Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
            )
        )
        or 0
    )
    return AssignmentSummary(
        not_started_count=counts.get("not_started", 0),
        in_progress_count=counts.get("in_progress", 0),
        on_hold_count=counts.get("on_hold", 0),
        completed_count=counts.get("completed", 0) + counts.get("submitted", 0),
        upcoming_count=upcoming_count,
        overdue_count=overdue_count,
    )
