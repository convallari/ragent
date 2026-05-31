from fastapi import APIRouter, Depends, Query
from fastapi_limiter.depends import RateLimiter

from backend.api.deps import get_evaluation_service
from backend.config.settings import get_settings
from backend.application.evaluation_service import EvaluationService
from celery_worker.tasks import run_offline_evaluation
from backend.domain.models.chat import FeedbackRequest

settings = get_settings()
router = APIRouter(tags=["evaluation"])


@router.post("/evaluation/feedback")
async def feedback(
    request: FeedbackRequest,
    service: EvaluationService = Depends(get_evaluation_service),
    _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60)),
):
    return await service.save_feedback(request)


@router.get("/evaluation/feedback")
async def list_feedback(
    limit: int = Query(default=50, ge=1, le=500),
    service: EvaluationService = Depends(get_evaluation_service),
    _=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60)),
):
    return {"items": await service.list_feedback(limit=limit)}


@router.post("/evaluation/offline")
async def offline_evaluation(_=Depends(RateLimiter(times=settings.rate_limit_per_minute, seconds=60))):
    task = run_offline_evaluation.delay()
    return {"status": "queued", "task_id": task.id}
