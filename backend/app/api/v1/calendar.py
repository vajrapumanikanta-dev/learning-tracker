from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.calendar import CalendarEvents
from app.schemas.common import ApiResponse
from app.services.calendar import get_calendar_events

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/events", response_model=ApiResponse[CalendarEvents])
def calendar_events(
    start_date: date,
    end_date: date,
    session: Session = Depends(get_db),
):
    return ApiResponse(
        data=get_calendar_events(session, start_date, end_date)
    )
