from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, or_, select, tuple_, update
from sqlalchemy.orm import Session, joinedload

from app.models import Assignment, Notification, Revision
from app.repositories.learning import commit_changes
from app.schemas.notifications import NotificationCollection, NotificationRead

REMINDER_WINDOW_DAYS = 7
NOTIFICATION_LIMIT = 50
ACTIVE_ASSIGNMENT_STATUSES = ("not_started", "in_progress", "on_hold")


def _reminder_text(category: str, due_date: date, today: date) -> tuple[str, str]:
    if due_date < today:
        timing = "is overdue"
        title = "Assignment overdue" if category == "assignment_due" else "Revision overdue"
    elif due_date == today:
        timing = "is due today"
        title = "Assignment due today" if category == "assignment_due" else "Revision due today"
    else:
        timing = f"is due on {due_date.isoformat()}"
        title = "Upcoming assignment" if category == "assignment_due" else "Upcoming revision"
    return title, timing


def _sync_reminders(session: Session, today: date) -> None:
    latest_date = today + timedelta(days=REMINDER_WINDOW_DAYS)
    assignments = session.scalars(
        select(Assignment)
        .options(joinedload(Assignment.subject))
        .where(
            Assignment.due_date <= latest_date,
            Assignment.due_date.is_not(None),
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        )
    ).all()
    revisions = session.scalars(
        select(Revision)
        .options(joinedload(Revision.subject))
        .where(
            Revision.scheduled_for <= latest_date,
            Revision.status == "pending",
        )
    ).all()

    eligible: dict[tuple[str, UUID, str], tuple[str, str, date]] = {}
    for record in assignments:
        if record.due_date is None:
            continue
        title, timing = _reminder_text("assignment_due", record.due_date, today)
        eligible[("assignment", record.id, "assignment_due")] = (
            title,
            f'"{record.title}" {timing} for {record.subject.name}.',
            record.due_date,
        )
    for record in revisions:
        title, timing = _reminder_text("revision_due", record.scheduled_for, today)
        eligible[("revision", record.id, "revision_due")] = (
            title,
            f'"{record.title}" {timing} for {record.subject.name}.',
            record.scheduled_for,
        )

    existing_filter = Notification.dismissed_at.is_(None)
    if eligible:
        existing_filter = or_(
            existing_filter,
            tuple_(
                Notification.source_type,
                Notification.source_id,
                Notification.category,
            ).in_(tuple(eligible)),
        )
    existing = session.scalars(
        select(Notification).where(
            Notification.category.in_(("assignment_due", "revision_due")),
            existing_filter,
        )
    ).all()
    existing_by_key = {
        (item.source_type, item.source_id, item.category): item for item in existing
    }
    now = datetime.now(timezone.utc)
    for key, (title, message, due_date) in eligible.items():
        item = existing_by_key.get(key)
        if item is None:
            item = Notification(
                source_type=key[0],
                source_id=key[1],
                category=key[2],
                title=title,
                message=message,
                due_date=due_date,
            )
            session.add(item)
            existing_by_key[key] = item
        else:
            item.title = title
            item.message = message
            item.due_date = due_date
    eligible_keys = set(eligible)
    for key, item in existing_by_key.items():
        if key not in eligible_keys and item.dismissed_at is None:
            item.dismissed_at = now
    commit_changes(session)


def list_notifications(
    session: Session,
    limit: int = NOTIFICATION_LIMIT,
    today: date | None = None,
) -> NotificationCollection:
    _sync_reminders(session, today or date.today())
    items = session.scalars(
        select(Notification)
        .where(Notification.dismissed_at.is_(None))
        .order_by(
            Notification.read_at.is_not(None),
            Notification.due_date,
            Notification.created_at.desc(),
        )
        .limit(limit)
    ).all()
    unread_count = int(
        session.scalar(
            select(func.count(Notification.id)).where(
                Notification.dismissed_at.is_(None),
                Notification.read_at.is_(None),
            )
        )
        or 0
    )
    return NotificationCollection(
        unread_count=unread_count,
        items=[NotificationRead.model_validate(item) for item in items],
    )


def mark_notification_read(
    session: Session,
    notification_id: UUID,
) -> NotificationRead:
    item = session.get(Notification, notification_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if item.read_at is None:
        item.read_at = datetime.now(timezone.utc)
        commit_changes(session)
        session.refresh(item)
    return NotificationRead.model_validate(item)


def dismiss_notification(session: Session, notification_id: UUID) -> None:
    item = session.get(Notification, notification_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if item.dismissed_at is None:
        item.dismissed_at = datetime.now(timezone.utc)
        commit_changes(session)


def mark_all_notifications_read(session: Session) -> int:
    result = session.execute(
        update(Notification)
        .where(
            Notification.read_at.is_(None),
            Notification.dismissed_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    updated = int(result.rowcount or 0)
    commit_changes(session)
    return updated
