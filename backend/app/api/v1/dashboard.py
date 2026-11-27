from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.common import ApiResponse
from app.schemas.dashboard import DashboardSummary
from app.services.dashboard import get_dashboard_summary

router = APIRouter()


@router.get(
    "/summary",
    response_model=ApiResponse[DashboardSummary],
    summary="Get dashboard summary",
)
def dashboard_summary(
    database: Session = Depends(get_db),
) -> ApiResponse[DashboardSummary]:
    return ApiResponse(
        data=get_dashboard_summary(database),
        message="Dashboard summary retrieved.",
    )
