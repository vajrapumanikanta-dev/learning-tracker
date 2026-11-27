from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.work_modules import (
    AssignmentCreate,
    AssignmentBucket,
    AssignmentPage,
    AssignmentRead,
    AssignmentStatus,
    AssignmentSummary,
    AssignmentUpdate,
    RevisionCreate,
    RevisionBucket,
    RevisionPage,
    RevisionRead,
    RevisionStatus,
    RevisionSummary,
    RevisionUpdate,
    WorkPriority,
)
from app.services import work_modules

revisions_router = APIRouter(prefix="/revisions", tags=["revisions"])
assignments_router = APIRouter(prefix="/assignments", tags=["assignments"])


@revisions_router.get("", response_model=ApiResponse[RevisionPage])
def revisions_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    priority: WorkPriority | None = None,
    revision_status: RevisionStatus | None = Query(default=None, alias="status"),
    bucket: RevisionBucket = "all",
    search: str | None = Query(default=None, max_length=200),
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=work_modules.list_revisions(
            session,
            page,
            page_size,
            date_from,
            date_to,
            subject_id,
            topic_id,
            priority,
            revision_status,
            bucket,
            search,
        )
    )


@revisions_router.get("/summary", response_model=ApiResponse[RevisionSummary])
def revisions_summary(session: Session = Depends(get_db)):
    return ApiResponse(data=work_modules.get_revision_summary(session))


@revisions_router.post(
    "",
    response_model=ApiResponse[RevisionRead],
    status_code=status.HTTP_201_CREATED,
)
def revisions_create(
    payload: RevisionCreate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=work_modules.create_revision(session, payload))


@revisions_router.get("/{revision_id}", response_model=ApiResponse[RevisionRead])
def revisions_get(revision_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=work_modules.get_revision(session, revision_id))


@revisions_router.patch("/{revision_id}", response_model=ApiResponse[RevisionRead])
def revisions_update(
    revision_id: UUID,
    payload: RevisionUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=work_modules.update_revision(session, revision_id, payload)
    )


@revisions_router.delete(
    "/{revision_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revisions_delete(revision_id: UUID, session: Session = Depends(get_db)):
    work_modules.delete_revision(session, revision_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@assignments_router.get("", response_model=ApiResponse[AssignmentPage])
def assignments_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    subject_id: UUID | None = None,
    topic_id: UUID | None = None,
    priority: WorkPriority | None = None,
    assignment_status: AssignmentStatus | None = Query(default=None, alias="status"),
    bucket: AssignmentBucket = "all",
    search: str | None = Query(default=None, max_length=200),
    sort: Literal["due_date", "created", "priority"] = "due_date",
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=work_modules.list_assignments(
            session,
            page,
            page_size,
            date_from,
            date_to,
            subject_id,
            topic_id,
            priority,
            assignment_status,
            bucket,
            search,
            sort,
        )
    )


@assignments_router.get(
    "/summary",
    response_model=ApiResponse[AssignmentSummary],
)
def assignments_summary(session: Session = Depends(get_db)):
    return ApiResponse(data=work_modules.get_assignment_summary(session))


@assignments_router.post(
    "",
    response_model=ApiResponse[AssignmentRead],
    status_code=status.HTTP_201_CREATED,
)
def assignments_create(
    payload: AssignmentCreate,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=work_modules.create_assignment(session, payload))


@assignments_router.get("/{assignment_id}", response_model=ApiResponse[AssignmentRead])
def assignments_get(assignment_id: UUID, session: Session = Depends(get_db)):
    return ApiResponse(data=work_modules.get_assignment(session, assignment_id))


@assignments_router.patch(
    "/{assignment_id}",
    response_model=ApiResponse[AssignmentRead],
)
def assignments_update(
    assignment_id: UUID,
    payload: AssignmentUpdate,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=work_modules.update_assignment(session, assignment_id, payload)
    )


@assignments_router.delete(
    "/{assignment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def assignments_delete(assignment_id: UUID, session: Session = Depends(get_db)):
    work_modules.delete_assignment(session, assignment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
