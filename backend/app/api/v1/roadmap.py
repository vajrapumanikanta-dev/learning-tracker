from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.roadmap import (
    LearningPriority,
    LearningResourceCreate,
    LearningResourceRead,
    LearningResourceType,
    LearningResourceUpdate,
    LearningStatus,
    PaginatedResult,
    PhaseCreate,
    PhaseRead,
    PhaseStatus,
    PhaseUpdate,
    SubjectCreate,
    SubjectRead,
    SubjectUpdate,
    SubtopicCreate,
    SubtopicRead,
    SubtopicUpdate,
    TopicCreate,
    TopicDifficulty,
    TopicRead,
    TopicUpdate,
    WeekCreate,
    WeekRead,
    WeekUpdate,
)
from app.services import roadmap

router = APIRouter()


@router.get("/phases", response_model=ApiResponse[PaginatedResult[PhaseRead]])
def phases_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    status_filter: PhaseStatus | None = Query(default=None, alias="status"),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_phases(session, page, page_size, search, status_filter)
    )


@router.post(
    "/phases",
    response_model=ApiResponse[PhaseRead],
    status_code=status.HTTP_201_CREATED,
)
def phases_create(payload: PhaseCreate, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.create_phase(session, payload))


@router.get("/phases/{phase_id}", response_model=ApiResponse[PhaseRead])
def phases_get(phase_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_phase(session, phase_id))


@router.patch("/phases/{phase_id}", response_model=ApiResponse[PhaseRead])
def phases_update(
    phase_id: UUID,
    payload: PhaseUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.update_phase(session, phase_id, payload))


@router.delete("/phases/{phase_id}", status_code=status.HTTP_204_NO_CONTENT)
def phases_delete(phase_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_phase(session, phase_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/weeks", response_model=ApiResponse[PaginatedResult[WeekRead]])
def weeks_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    phase_id: UUID | None = None,
    week_number: int | None = Query(default=None, ge=1, le=36),
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_weeks(
            session, page, page_size, phase_id, week_number, search
        )
    )


@router.post(
    "/weeks",
    response_model=ApiResponse[WeekRead],
    status_code=status.HTTP_201_CREATED,
)
def weeks_create(payload: WeekCreate, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.create_week(session, payload))


@router.get("/weeks/{week_id}", response_model=ApiResponse[WeekRead])
def weeks_get(week_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_week(session, week_id))


@router.patch("/weeks/{week_id}", response_model=ApiResponse[WeekRead])
def weeks_update(
    week_id: UUID,
    payload: WeekUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.update_week(session, week_id, payload))


@router.delete("/weeks/{week_id}", status_code=status.HTTP_204_NO_CONTENT)
def weeks_delete(week_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_week(session, week_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/subjects", response_model=ApiResponse[PaginatedResult[SubjectRead]])
def subjects_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    phase_id: UUID | None = None,
    week_id: UUID | None = None,
    status_filter: LearningStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_subjects(
            session, page, page_size, phase_id, week_id, status_filter, search
        )
    )


@router.post(
    "/subjects",
    response_model=ApiResponse[SubjectRead],
    status_code=status.HTTP_201_CREATED,
)
def subjects_create(payload: SubjectCreate, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.create_subject(session, payload))


@router.get("/subjects/{subject_id}", response_model=ApiResponse[SubjectRead])
def subjects_get(subject_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_subject(session, subject_id))


@router.patch("/subjects/{subject_id}", response_model=ApiResponse[SubjectRead])
def subjects_update(
    subject_id: UUID,
    payload: SubjectUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.update_subject(session, subject_id, payload))


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def subjects_delete(subject_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_subject(session, subject_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/topics", response_model=ApiResponse[PaginatedResult[TopicRead]])
def topics_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    subject_id: UUID | None = None,
    status_filter: LearningStatus | None = Query(default=None, alias="status"),
    difficulty: TopicDifficulty | None = None,
    priority: LearningPriority | None = None,
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_topics(
            session,
            page,
            page_size,
            subject_id,
            status_filter,
            difficulty,
            priority,
            search,
        )
    )


@router.post(
    "/topics",
    response_model=ApiResponse[TopicRead],
    status_code=status.HTTP_201_CREATED,
)
def topics_create(payload: TopicCreate, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.create_topic(session, payload))


@router.get("/topics/{topic_id}", response_model=ApiResponse[TopicRead])
def topics_get(topic_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_topic(session, topic_id))


@router.patch("/topics/{topic_id}", response_model=ApiResponse[TopicRead])
def topics_update(
    topic_id: UUID,
    payload: TopicUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.update_topic(session, topic_id, payload))


@router.delete("/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def topics_delete(topic_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_topic(session, topic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/subtopics", response_model=ApiResponse[PaginatedResult[SubtopicRead]])
def subtopics_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    topic_id: UUID | None = None,
    status_filter: LearningStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_subtopics(
            session, page, page_size, topic_id, status_filter, search
        )
    )


@router.post(
    "/subtopics",
    response_model=ApiResponse[SubtopicRead],
    status_code=status.HTTP_201_CREATED,
)
def subtopics_create(payload: SubtopicCreate, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.create_subtopic(session, payload))


@router.get("/subtopics/{subtopic_id}", response_model=ApiResponse[SubtopicRead])
def subtopics_get(subtopic_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_subtopic(session, subtopic_id))


@router.patch("/subtopics/{subtopic_id}", response_model=ApiResponse[SubtopicRead])
def subtopics_update(
    subtopic_id: UUID,
    payload: SubtopicUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.update_subtopic(session, subtopic_id, payload))


@router.delete("/subtopics/{subtopic_id}", status_code=status.HTTP_204_NO_CONTENT)
def subtopics_delete(subtopic_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_subtopic(session, subtopic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/learning-resources",
    response_model=ApiResponse[PaginatedResult[LearningResourceRead]],
)
def learning_resources_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    resource_type: LearningResourceType | None = None,
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.list_learning_resources(
            session,
            page,
            page_size,
            subject_id,
            topic_id,
            resource_type,
            search,
        )
    )


@router.post(
    "/learning-resources",
    response_model=ApiResponse[LearningResourceRead],
    status_code=status.HTTP_201_CREATED,
)
def learning_resources_create(
    payload: LearningResourceCreate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=roadmap.create_learning_resource(session, payload))


@router.get(
    "/learning-resources/{resource_id}",
    response_model=ApiResponse[LearningResourceRead],
)
def learning_resources_get(resource_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=roadmap.get_learning_resource(session, resource_id))


@router.patch(
    "/learning-resources/{resource_id}",
    response_model=ApiResponse[LearningResourceRead],
)
def learning_resources_update(
    resource_id: UUID,
    payload: LearningResourceUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=roadmap.update_learning_resource(session, resource_id, payload)
    )


@router.delete(
    "/learning-resources/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def learning_resources_delete(resource_id: UUID, session: Session = Depends(get_db)):
    roadmap.delete_learning_resource(session, resource_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
