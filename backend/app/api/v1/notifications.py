from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.notifications import NotificationCollection, NotificationRead
from app.services.notifications import (
    dismiss_notification,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=ApiResponse[NotificationCollection])
def notifications_list(
    limit: int = Query(default=50, ge=1, le=100),
    session: Session = Depends(get_db),
):
    return ApiResponse(data=list_notifications(session, limit))


@router.post("/read-all", response_model=ApiResponse[dict[str, int]])
def notifications_read_all(session: Session = Depends(get_db)):
    return ApiResponse(data={"updated_count": mark_all_notifications_read(session)})


@router.patch(
    "/{notification_id}/read",
    response_model=ApiResponse[NotificationRead],
)
def notifications_read(
    notification_id: UUID,
    session: Session = Depends(get_db),
):
    return ApiResponse(data=mark_notification_read(session, notification_id))


@router.patch("/{notification_id}/dismiss", status_code=204)
def notifications_dismiss(
    notification_id: UUID,
    session: Session = Depends(get_db),
):
    dismiss_notification(session, notification_id)
    return Response(status_code=204)
