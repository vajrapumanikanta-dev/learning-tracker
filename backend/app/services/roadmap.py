from math import ceil
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ResourceConflict
from app.models import (
    ActivityLog,
    Assignment,
    InterviewQuestion,
    LearningResource,
    Phase,
    Revision,
    StudySession,
    Subject,
    SubjectWeek,
    Subtopic,
    Topic,
    Week,
)
from app.models.roadmap import topic_prerequisites
from app.repositories.learning import delete, get_page, save
from app.schemas.roadmap import (
    LearningResourceCreate,
    LearningResourceRead,
    LearningResourceUpdate,
    PaginatedResult,
    PhaseCreate,
    PhaseRead,
    PhaseUpdate,
    SubjectCreate,
    SubjectRead,
    SubjectUpdate,
    SubtopicCreate,
    SubtopicRead,
    SubtopicUpdate,
    TopicCreate,
    TopicRead,
    TopicUpdate,
    WeekCreate,
    WeekRead,
    WeekUpdate,
)


def _not_found(resource_name: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{resource_name} not found.")


def _require(session: Session, model: type[Any], resource_id: UUID, name: str):
    resource = session.get(model, resource_id)
    if resource is None:
        raise _not_found(name)
    return resource


def _page_result(items: list[Any], total: int, page: int, page_size: int):
    return PaginatedResult(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=ceil(total / page_size) if total else 0,
    )


def _subject_read(subject: Subject) -> SubjectRead:
    return SubjectRead(
        id=subject.id,
        phase_id=subject.phase_id,
        name=subject.name,
        description=subject.description,
        display_order=subject.display_order,
        start_date=subject.start_date,
        target_end_date=subject.target_end_date,
        status=subject.status,
        week_ids=[link.week_id for link in subject.week_links],
        created_at=subject.created_at,
        updated_at=subject.updated_at,
    )


def _validate_date_order(start_date, target_end_date, start_label: str) -> None:
    if (
        start_date is not None
        and target_end_date is not None
        and target_end_date < start_date
    ):
        raise HTTPException(
            status_code=422,
            detail=f"Target end date must not precede {start_label}.",
        )


def _week_objects_for_phase(
    session: Session,
    phase_id: UUID,
    week_ids: list[UUID],
) -> list[Week]:
    if not week_ids:
        return []
    weeks = session.scalars(select(Week).where(Week.id.in_(week_ids))).all()
    week_by_id = {week.id: week for week in weeks}
    missing_ids = set(week_ids) - week_by_id.keys()
    if missing_ids:
        raise _not_found("One or more weeks")
    if any(week.phase_id != phase_id for week in weeks):
        raise HTTPException(
            status_code=422,
            detail="Every linked week must belong to the subject's phase.",
        )
    return [week_by_id[week_id] for week_id in week_ids]


def _has_any(session: Session, *conditions) -> bool:
    if not conditions:
        return False
    checks = [select(1).where(condition).exists() for condition in conditions]
    return any(session.execute(select(*checks)).one())


def _ensure_no_references(
    session: Session,
    resource_id: UUID,
    message: str,
    *conditions,
) -> None:
    activity_reference = ActivityLog.entity_id == resource_id
    if _has_any(session, *conditions, activity_reference):
        raise ResourceConflict(message)


def _validate_resource_parent(
    session: Session,
    subject_id: UUID | None,
    topic_id: UUID | None,
) -> None:
    if (subject_id is None) == (topic_id is None):
        raise HTTPException(
            status_code=422,
            detail="A learning resource must belong to exactly one subject or topic.",
        )
    if subject_id is not None:
        _require(session, Subject, subject_id, "Subject")
    if topic_id is not None:
        _require(session, Topic, topic_id, "Topic")


def list_phases(
    session: Session,
    page: int,
    page_size: int,
    search: str | None = None,
    status: str | None = None,
):
    statement = select(Phase)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(Phase.name.ilike(pattern), Phase.description.ilike(pattern))
        )
    if status:
        statement = statement.where(Phase.status == status)
    statement = statement.order_by(Phase.display_order, Phase.name)
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [PhaseRead.model_validate(item) for item in items], total, page, page_size
    )


def get_phase(session: Session, phase_id: UUID) -> PhaseRead:
    return PhaseRead.model_validate(_require(session, Phase, phase_id, "Phase"))


def create_phase(session: Session, payload: PhaseCreate) -> PhaseRead:
    phase = save(session, Phase(**payload.model_dump()))
    return PhaseRead.model_validate(phase)


def update_phase(
    session: Session,
    phase_id: UUID,
    payload: PhaseUpdate,
) -> PhaseRead:
    phase = _require(session, Phase, phase_id, "Phase")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    _validate_date_order(
        changes.get("start_date", phase.start_date),
        changes.get("target_end_date", phase.target_end_date),
        "the start date",
    )
    for field, value in changes.items():
        setattr(phase, field, value)
    return PhaseRead.model_validate(save(session, phase))


def delete_phase(session: Session, phase_id: UUID) -> None:
    phase = _require(session, Phase, phase_id, "Phase")
    _ensure_no_references(
        session,
        phase_id,
        "Remove or move this phase's weeks and subjects before deleting it.",
        Subject.phase_id == phase_id,
        Week.phase_id == phase_id,
    )
    delete(session, phase)


def list_weeks(
    session: Session,
    page: int,
    page_size: int,
    phase_id: UUID | None = None,
    week_number: int | None = None,
    search: str | None = None,
):
    statement = select(Week)
    if phase_id is not None:
        statement = statement.where(Week.phase_id == phase_id)
    if week_number is not None:
        statement = statement.where(Week.week_number == week_number)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(Week.title.ilike(pattern), Week.goal.ilike(pattern))
        )
    statement = statement.order_by(Week.week_number)
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [WeekRead.model_validate(item) for item in items], total, page, page_size
    )


def get_week(session: Session, week_id: UUID) -> WeekRead:
    return WeekRead.model_validate(_require(session, Week, week_id, "Week"))


def create_week(session: Session, payload: WeekCreate) -> WeekRead:
    phase = _require(session, Phase, payload.phase_id, "Phase")
    week = Week(
        phase=phase,
        week_number=payload.week_number,
        title=payload.title,
        goal=payload.goal,
    )
    return WeekRead.model_validate(save(session, week))


def update_week(
    session: Session,
    week_id: UUID,
    payload: WeekUpdate,
) -> WeekRead:
    week = _require(session, Week, week_id, "Week")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    target_phase_id = changes.get("phase_id", week.phase_id)
    if target_phase_id != week.phase_id:
        if _has_any(session, SubjectWeek.week_id == week_id):
            raise ResourceConflict(
                "Unlink subjects from this week before moving it to another phase."
            )
        week.phase = _require(session, Phase, target_phase_id, "Phase")
    for field, value in changes.items():
        if field != "phase_id":
            setattr(week, field, value)
    return WeekRead.model_validate(save(session, week))


def delete_week(session: Session, week_id: UUID) -> None:
    week = _require(session, Week, week_id, "Week")
    _ensure_no_references(
        session,
        week_id,
        "Unlink subjects from this week before deleting it.",
        SubjectWeek.week_id == week_id,
    )
    delete(session, week)


def list_subjects(
    session: Session,
    page: int,
    page_size: int,
    phase_id: UUID | None = None,
    week_id: UUID | None = None,
    status: str | None = None,
    search: str | None = None,
):
    statement = select(Subject).options(selectinload(Subject.week_links))
    if phase_id is not None:
        statement = statement.where(Subject.phase_id == phase_id)
    if week_id is not None:
        statement = statement.where(
            Subject.id.in_(
                select(SubjectWeek.subject_id).where(SubjectWeek.week_id == week_id)
            )
        )
    if status:
        statement = statement.where(Subject.status == status)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(Subject.name.ilike(pattern), Subject.description.ilike(pattern))
        )
    statement = statement.order_by(
        Subject.phase_id, Subject.display_order, Subject.name
    )
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [_subject_read(item) for item in items], total, page, page_size
    )


def get_subject(session: Session, subject_id: UUID) -> SubjectRead:
    subject = session.scalar(
        select(Subject)
        .options(selectinload(Subject.week_links))
        .where(Subject.id == subject_id)
    )
    if subject is None:
        raise _not_found("Subject")
    return _subject_read(subject)


def create_subject(session: Session, payload: SubjectCreate) -> SubjectRead:
    phase = _require(session, Phase, payload.phase_id, "Phase")
    weeks = _week_objects_for_phase(session, phase.id, payload.week_ids)
    subject = Subject(
        phase=phase,
        name=payload.name,
        description=payload.description,
        display_order=payload.display_order,
        start_date=payload.start_date,
        target_end_date=payload.target_end_date,
        status=payload.status,
        weeks=weeks,
    )
    return _subject_read(save(session, subject))


def update_subject(
    session: Session,
    subject_id: UUID,
    payload: SubjectUpdate,
) -> SubjectRead:
    subject = session.scalar(
        select(Subject)
        .options(selectinload(Subject.week_links))
        .where(Subject.id == subject_id)
    )
    if subject is None:
        raise _not_found("Subject")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")

    phase_id = changes.get("phase_id", subject.phase_id)
    if phase_id != subject.phase_id:
        phase = _require(session, Phase, phase_id, "Phase")
        if "week_ids" not in changes and any(
            link.phase_id != phase.id for link in subject.week_links
        ):
            raise ResourceConflict(
                "Provide week_ids from the new phase when moving a linked subject."
            )
        subject.phase = phase

    if "week_ids" in changes and changes["week_ids"] is not None:
        selected_weeks = _week_objects_for_phase(
            session,
            phase_id,
            changes.pop("week_ids"),
        )
        subject.weeks = selected_weeks
    changes.pop("week_ids", None)
    changes.pop("phase_id", None)

    _validate_date_order(
        changes.get("start_date", subject.start_date),
        changes.get("target_end_date", subject.target_end_date),
        "the start date",
    )
    for field, value in changes.items():
        setattr(subject, field, value)
    return _subject_read(save(session, subject))


def delete_subject(session: Session, subject_id: UUID) -> None:
    subject = _require(session, Subject, subject_id, "Subject")
    _ensure_no_references(
        session,
        subject_id,
        "This subject has linked weeks, topics, study history, or other learning data. "
        "Remove or move those records before deleting the subject.",
        SubjectWeek.subject_id == subject_id,
        Topic.subject_id == subject_id,
        StudySession.subject_id == subject_id,
        Assignment.subject_id == subject_id,
        Revision.subject_id == subject_id,
        LearningResource.subject_id == subject_id,
        InterviewQuestion.subject_id == subject_id,
    )
    delete(session, subject)


def list_topics(
    session: Session,
    page: int,
    page_size: int,
    subject_id: UUID | None = None,
    status: str | None = None,
    difficulty: str | None = None,
    priority: str | None = None,
    search: str | None = None,
):
    statement = select(Topic)
    if subject_id is not None:
        statement = statement.where(Topic.subject_id == subject_id)
    if status:
        statement = statement.where(Topic.status == status)
    if difficulty:
        statement = statement.where(Topic.difficulty == difficulty)
    if priority:
        statement = statement.where(Topic.priority == priority)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(Topic.name.ilike(pattern), Topic.description.ilike(pattern))
        )
    statement = statement.order_by(
        Topic.subject_id, Topic.display_order, Topic.name
    )
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [TopicRead.model_validate(item) for item in items], total, page, page_size
    )


def get_topic(session: Session, topic_id: UUID) -> TopicRead:
    return TopicRead.model_validate(_require(session, Topic, topic_id, "Topic"))


def create_topic(session: Session, payload: TopicCreate) -> TopicRead:
    subject = _require(session, Subject, payload.subject_id, "Subject")
    topic = Topic(subject=subject, **payload.model_dump(exclude={"subject_id"}))
    return TopicRead.model_validate(save(session, topic))


def update_topic(
    session: Session,
    topic_id: UUID,
    payload: TopicUpdate,
) -> TopicRead:
    topic = _require(session, Topic, topic_id, "Topic")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    subject_id = changes.pop("subject_id", topic.subject_id)
    if subject_id != topic.subject_id:
        has_history = _has_any(
            session,
            StudySession.topic_id == topic_id,
            Assignment.topic_id == topic_id,
        )
        if has_history:
            raise ResourceConflict(
                "A topic with study sessions or assignments cannot be moved."
            )
        topic.subject = _require(session, Subject, subject_id, "Subject")
    _validate_date_order(
        changes.get("started_at", topic.started_at),
        changes.get("completed_at", topic.completed_at),
        "the start date",
    )
    for field, value in changes.items():
        setattr(topic, field, value)
    return TopicRead.model_validate(save(session, topic))


def delete_topic(session: Session, topic_id: UUID) -> None:
    _require(session, Topic, topic_id, "Topic")
    _ensure_no_references(
        session,
        topic_id,
        "This topic has linked subtopics, study history, assignments, revisions, "
        "resources, or prerequisites. Remove or move those records before deleting it.",
        Subtopic.topic_id == topic_id,
        StudySession.topic_id == topic_id,
        Assignment.topic_id == topic_id,
        Revision.topic_id == topic_id,
        LearningResource.topic_id == topic_id,
        topic_prerequisites.c.topic_id == topic_id,
        topic_prerequisites.c.prerequisite_topic_id == topic_id,
    )
    topic = session.get(Topic, topic_id)
    if topic is not None:
        delete(session, topic)


def list_subtopics(
    session: Session,
    page: int,
    page_size: int,
    topic_id: UUID | None = None,
    status: str | None = None,
    search: str | None = None,
):
    statement = select(Subtopic)
    if topic_id is not None:
        statement = statement.where(Subtopic.topic_id == topic_id)
    if status:
        statement = statement.where(Subtopic.status == status)
    if search:
        statement = statement.where(Subtopic.name.ilike(f"%{search.strip()}%"))
    statement = statement.order_by(
        Subtopic.topic_id, Subtopic.display_order, Subtopic.name
    )
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [SubtopicRead.model_validate(item) for item in items], total, page, page_size
    )


def get_subtopic(session: Session, subtopic_id: UUID) -> SubtopicRead:
    return SubtopicRead.model_validate(
        _require(session, Subtopic, subtopic_id, "Subtopic")
    )


def create_subtopic(session: Session, payload: SubtopicCreate) -> SubtopicRead:
    topic = _require(session, Topic, payload.topic_id, "Topic")
    subtopic = Subtopic(topic=topic, **payload.model_dump(exclude={"topic_id"}))
    return SubtopicRead.model_validate(save(session, subtopic))


def update_subtopic(
    session: Session,
    subtopic_id: UUID,
    payload: SubtopicUpdate,
) -> SubtopicRead:
    subtopic = _require(session, Subtopic, subtopic_id, "Subtopic")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    topic_id = changes.pop("topic_id", subtopic.topic_id)
    if topic_id != subtopic.topic_id:
        subtopic.topic = _require(session, Topic, topic_id, "Topic")
    for field, value in changes.items():
        setattr(subtopic, field, value)
    return SubtopicRead.model_validate(save(session, subtopic))


def delete_subtopic(session: Session, subtopic_id: UUID) -> None:
    subtopic = _require(session, Subtopic, subtopic_id, "Subtopic")
    _ensure_no_references(
        session,
        subtopic_id,
        "This subtopic has activity history and cannot be deleted.",
    )
    delete(session, subtopic)


def list_learning_resources(
    session: Session,
    page: int,
    page_size: int,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    resource_type: str | None = None,
    search: str | None = None,
):
    statement = select(LearningResource)
    if subject_id is not None:
        statement = statement.where(LearningResource.subject_id == subject_id)
    if topic_id is not None:
        statement = statement.where(LearningResource.topic_id == topic_id)
    if resource_type:
        statement = statement.where(LearningResource.resource_type == resource_type)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                LearningResource.title.ilike(pattern),
                LearningResource.description.ilike(pattern),
                LearningResource.url.ilike(pattern),
            )
        )
    statement = statement.order_by(LearningResource.title)
    items, total = get_page(session, statement, page, page_size)
    return _page_result(
        [LearningResourceRead.model_validate(item) for item in items],
        total,
        page,
        page_size,
    )


def get_learning_resource(
    session: Session,
    resource_id: UUID,
) -> LearningResourceRead:
    return LearningResourceRead.model_validate(
        _require(session, LearningResource, resource_id, "Learning resource")
    )


def create_learning_resource(
    session: Session,
    payload: LearningResourceCreate,
) -> LearningResourceRead:
    _validate_resource_parent(session, payload.subject_id, payload.topic_id)
    resource = save(session, LearningResource(**payload.model_dump()))
    return LearningResourceRead.model_validate(resource)


def update_learning_resource(
    session: Session,
    resource_id: UUID,
    payload: LearningResourceUpdate,
) -> LearningResourceRead:
    resource = _require(session, LearningResource, resource_id, "Learning resource")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    _validate_resource_parent(
        session,
        changes.get("subject_id", resource.subject_id),
        changes.get("topic_id", resource.topic_id),
    )
    for field, value in changes.items():
        setattr(resource, field, value)
    return LearningResourceRead.model_validate(save(session, resource))


def delete_learning_resource(session: Session, resource_id: UUID) -> None:
    resource = _require(session, LearningResource, resource_id, "Learning resource")
    _ensure_no_references(
        session,
        resource_id,
        "This resource has activity history and cannot be deleted.",
    )
    delete(session, resource)
