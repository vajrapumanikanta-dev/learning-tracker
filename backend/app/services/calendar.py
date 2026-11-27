from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Assignment, Revision, StudySession
from app.schemas.calendar import CalendarEvent, CalendarEvents


def get_calendar_events(
    session: Session,
    start_date: date,
    end_date: date,
) -> CalendarEvents:
    if start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="The start date must not be later than the end date.",
        )
    if (end_date - start_date).days > 366:
        raise HTTPException(
            status_code=422,
            detail="Calendar ranges must not exceed 367 days.",
        )

    study_sessions = session.scalars(
        select(StudySession)
        .options(
            joinedload(StudySession.subject),
            joinedload(StudySession.topic),
        )
        .where(StudySession.study_date.between(start_date, end_date))
    ).all()
    revisions = session.scalars(
        select(Revision)
        .options(
            joinedload(Revision.subject),
            joinedload(Revision.topic),
        )
        .where(Revision.scheduled_for.between(start_date, end_date))
    ).all()
    assignments = session.scalars(
        select(Assignment)
        .options(
            joinedload(Assignment.subject),
            joinedload(Assignment.topic),
        )
        .where(Assignment.due_date.between(start_date, end_date))
    ).all()

    events = [
        CalendarEvent(
            id=record.id,
            event_type="study_session",
            title=record.title,
            event_date=record.study_date,
            start_time=record.start_time,
            end_time=record.end_time,
            subject_id=record.subject_id,
            subject_name=record.subject.name,
            topic_id=record.topic_id,
            topic_name=record.topic.name if record.topic else None,
            status=record.status,
            details=record.notes,
        )
        for record in study_sessions
    ]
    events.extend(
        CalendarEvent(
            id=record.id,
            event_type="revision",
            title=record.title,
            event_date=record.scheduled_for,
            start_time=record.scheduled_time,
            subject_id=record.subject_id,
            subject_name=record.subject.name,
            topic_id=record.topic_id,
            topic_name=record.topic.name if record.topic else None,
            status=record.status,
            priority=record.priority,
            details=record.notes,
        )
        for record in revisions
    )
    events.extend(
        CalendarEvent(
            id=record.id,
            event_type="assignment",
            title=record.title,
            event_date=record.due_date,
            subject_id=record.subject_id,
            subject_name=record.subject.name,
            topic_id=record.topic_id,
            topic_name=record.topic.name if record.topic else None,
            status=record.status,
            priority=record.priority,
            details=record.description or record.remarks,
        )
        for record in assignments
        if record.due_date is not None
    )
    events.sort(
        key=lambda event: (
            event.event_date,
            event.start_time is None,
            event.start_time.isoformat() if event.start_time else "99:99:99",
            event.event_type,
            event.title.casefold(),
        )
    )
    return CalendarEvents(
        start_date=start_date,
        end_date=end_date,
        events=events,
        study_session_count=len(study_sessions),
        revision_count=len(revisions),
        assignment_count=sum(record.due_date is not None for record in assignments),
    )
