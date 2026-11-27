from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.study_sessions import (
    ActivityType,
    StudyDifficulty,
    StudySessionCreate,
    StudySessionPage,
    StudySessionRead,
    StudySessionSummary,
    StudySessionUpdate,
    StudySort,
)
from app.services import study_sessions

router = APIRouter(prefix="/study-sessions", tags=["study sessions"])


@router.get("", response_model=ApiResponse[StudySessionPage])
def study_sessions_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    activity_type: ActivityType | None = None,
    difficulty: StudyDifficulty | None = None,
    search: str | None = Query(default=None, max_length=200),
    sort: StudySort = "recent",
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=study_sessions.list_study_sessions(
            session,
            page,
            page_size,
            date_from,
            date_to,
            subject_id,
            topic_id,
            activity_type,
            difficulty,
            search,
            sort,
        )
    )


@router.get("/today", response_model=ApiResponse[list[StudySessionRead]])
def study_sessions_today(session: Session = Depends(get_db)):
    return ApiResponse(data=study_sessions.get_today_study_sessions(session))


@router.get("/summary", response_model=ApiResponse[StudySessionSummary])
def study_sessions_summary(
    start_date: date,
    end_date: date,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=study_sessions.get_study_session_summary(
            session, start_date, end_date
        )
    )


@router.post(
    "",
    response_model=ApiResponse[StudySessionRead],
    status_code=status.HTTP_201_CREATED,
)
def study_sessions_create(
    payload: StudySessionCreate,
    session: Session = Depends(get_db),
    idempotency_key: Annotated[UUID | None, Header(alias="Idempotency-Key")] = None,
):
    return ApiResponse(
        data=study_sessions.create_study_session(
            session, payload, idempotency_key
        )
    )


@router.get("/{session_id}", response_model=ApiResponse[StudySessionRead])
def study_sessions_get(session_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=study_sessions.get_study_session(session, session_id))


@router.patch("/{session_id}", response_model=ApiResponse[StudySessionRead])
def study_sessions_update(
    session_id: UUID,
    payload: StudySessionUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=study_sessions.update_study_session(session, session_id, payload)
    )


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def study_sessions_delete(session_id: UUID, session: Session = Depends(get_db)):
    study_sessions.delete_study_session(session, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
