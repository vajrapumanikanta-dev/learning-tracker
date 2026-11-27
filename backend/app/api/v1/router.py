from fastapi import APIRouter, Depends

from app.api.v1.auth import router as auth_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.calendar import router as calendar_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.health import router as health_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.roadmap import router as roadmap_router
from app.api.v1.study_sessions import router as study_sessions_router
from app.api.v1.work_modules import assignments_router, revisions_router
from app.auth.dependencies import require_authenticated_request

router = APIRouter()
router.include_router(health_router, tags=["health"])
router.include_router(auth_router, prefix="/auth", tags=["authentication"])

private_router = APIRouter(
    dependencies=[Depends(require_authenticated_request)]
)
private_router.include_router(
    dashboard_router, prefix="/dashboard", tags=["dashboard"]
)
private_router.include_router(roadmap_router, tags=["learning management"])
private_router.include_router(study_sessions_router)
private_router.include_router(revisions_router)
private_router.include_router(assignments_router)
private_router.include_router(calendar_router)
private_router.include_router(analytics_router)
private_router.include_router(notifications_router)
router.include_router(private_router)
