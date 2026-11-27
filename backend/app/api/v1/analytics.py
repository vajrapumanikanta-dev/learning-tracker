from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.analytics import LearningAnalytics
from app.schemas.common import ApiResponse
from app.services.analytics import get_learning_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=ApiResponse[LearningAnalytics])
def learning_analytics(
    start_date: date | None = None,
    end_date: date | None = None,
    session: Session = Depends(get_db),
):
    current_date = date.today()
    final_date = end_date or current_date
    initial_date = start_date or (final_date - timedelta(days=29))
    return ApiResponse(
        data=get_learning_analytics(session, initial_date, final_date)
    )
