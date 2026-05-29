from fastapi import APIRouter, Depends

from backend.api.deps import get_evaluation_service
from backend.application.evaluation_service import EvaluationService
from backend.domain.models.chat import FeedbackRequest

router = APIRouter(tags=["evaluation"])


@router.post("/evaluation/feedback")
async def feedback(request: FeedbackRequest, service: EvaluationService = Depends(get_evaluation_service)):
    return await service.save_feedback(request)
